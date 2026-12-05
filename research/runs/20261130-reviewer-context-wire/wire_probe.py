"""Offline context wire probe: existing fixed keyless fixtures, no real provider."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
import threading

from tokenizers import Tokenizer
from historical import ROOT, agent, parse_review, source_case
from historical_keyless import Scripted as Historical
from packet_keyless import Scripted as Packet
from packet import packet, source, validate
from smoke import serve


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def json_text(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def reference(messages, tools, encode, tok):
    """Reference rendering, not evidence of hosted provider serialization."""
    messages = copy.deepcopy(messages)
    if tools:
        if messages[0]["role"] != "system":
            messages.insert(0, {"role": "system", "content": ""})
        messages[0]["tools"] = tools
    rendered = encode(messages, thinking_mode="chat")
    return rendered, tok.encode(rendered, add_special_tokens=False).ids


def flattened(messages):
    out = copy.deepcopy(messages)
    for m in out:
        content = m.get("content")
        if m["role"] == "user" and isinstance(content, list):
            assert all(b["type"] == "text" for b in content)
            m["content"] = "\n\n".join(b["text"] for b in content)
    return out


def describe_request(body, version, scenario, turn, encode, tok):
    messages = body["messages"]
    rendered, tokens = reference(messages, body.get("tools"), encode, tok)
    flat, flat_ids = reference(flattened(messages), body.get("tools"), encode, tok)
    req = {"version":version,"scenario":scenario,"turn":turn,"messages":len(messages),
           "tools":len(body.get("tools") or []),"canonical_json_bytes":len(json_text(body).encode()),
           "reference_prompt_chars":len(rendered),"reference_token_count":len(tokens),
           "reference_flatten_equal":rendered==flat and tokens==flat_ids,
           "reference_prompt_sha256":digest(rendered),
           "rendered_tool_result_markers":rendered.count("<tool_result>"),
           "scope":"PUBLIC_FIXTURE_LOOPBACK_ONLY"}
    blocks, links = describe_messages(messages, version, scenario, turn)
    return req,blocks,links


def describe_messages(messages, version, scenario, turn):
    blocks, links = [], []
    for mi,m in enumerate(messages):
        role=m["role"]
        common={"version":version,"scenario":scenario,"turn":turn,"message_index":mi,"role":role}
        blocks.extend(describe_blocks(m.get("content"), common))
        for tc in m.get("tool_calls") or []:
            links.append(common|{"kind":"proposal","call_id":tc["id"],"tool":tc["function"]["name"]})
        if role=="tool":
            links.append(common|{"kind":"result","call_id":m["tool_call_id"],"tool":m.get("name")})
    return blocks, links


def describe_blocks(content, common):
    shape="array" if isinstance(content,list) else "string" if isinstance(content,str) else "null"
    parts=content if isinstance(content,list) else [{"type":"text","text":content or ""}]
    blocks=[]
    for bi,b in enumerate(parts):
        text=b.get("text","") if isinstance(b,dict) else ""
        blocks.append(common|{"block_index":bi,"shape":shape,"kind":b.get("type","unknown"),
                              "chars":len(text),"sha256":digest(text),
                              "system_reminder":text.startswith("<system-reminder>")})
    return blocks


def run_fixture(binary, scenario, observe):
    script=Historical() if scenario=="historical" else Packet("off",2048)
    original=script.next
    def capture(body):
        observe(body)
        return original(body)
    script.next=capture
    server=serve(script)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    trace={}
    try:
        if scenario=="historical":
            raw, reads=agent(binary,server.server_port,source_case("a"),
                             (ROOT/"fixtures/specd-check").read_text(),trace)
            assert parse_review(raw)["verdict"]=="BUG"
            assert reads==["reviewer-qa.yml","specd-check"] and script.count==3
        else:
            code=source("a")
            raw,reads=agent(binary,server.server_port,"","",trace,packet=packet(code))
            assert validate(raw,code)["verdict"]=="CLEAN" and not reads
            assert len(script.budget.requests)==1
        assert trace["exit"]==0 and trace["terminal_kind"]=="completed" and not script.errors
    finally:
        server.shutdown()
        server.server_close()
        thread.join(3)


def controls(encode,tok):
    block=lambda text:{"type":"text","text":text}
    msg=lambda content:{"role":"user","content":content}
    cases={
        "string_with_separator":[msg("alpha\n\nbeta")],
        "one_text_block":[msg([block("alpha\n\nbeta")])],
        "two_text_blocks":[msg([block("alpha"),block("beta")])],
        "two_user_messages":[msg("alpha"),msg("beta")],
        "string_without_separator":[msg("alphabeta")],
        "system_role":[{"role":"system","content":"alpha"},msg("beta")],
    }
    out=[]
    base,base_ids=reference(cases["string_with_separator"],[],encode,tok)
    for name,messages in cases.items():
        prompt,ids=reference(messages,[],encode,tok)
        out.append({"name":name,"equal_prompt":prompt==base,"equal_tokens":ids==base_ids,
                    "tokens":len(ids),"prompt_sha256":digest(prompt)})
    assert all(r["equal_tokens"] for r in out[:4])
    assert not out[4]["equal_tokens"] and not out[5]["equal_tokens"]
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoder-dir",type=Path,required=True)
    parser.add_argument("--rc",required=True)
    parser.add_argument("--alpha",required=True)
    args=parser.parse_args()
    sys.path.insert(0,str(args.encoder_dir))
    from encoding import encode_messages
    tok=Tokenizer.from_file(str(args.encoder_dir/"tokenizer.json"))
    requests,blocks,links=[],[],[]
    for version,binary in (("0.2.2-rc.5",args.rc),("0.2.3-alpha.3",args.alpha)):
        for scenario in ("historical","packet"):
            start=len(requests)
            def observe(body):
                r,b,l=describe_request(body,version,scenario,len(requests)-start+1,encode_messages,tok)
                requests.append(r);blocks.extend(b);links.extend(l)
            run_fixture(str(Path(binary).resolve()),scenario,observe)
    assert len(requests)==8 and all(r["reference_flatten_equal"] for r in requests)
    code=source("a")
    lines=[{"source_sha256":digest(code),"line_no":i,"text":line}
           for i,line in enumerate(code.splitlines(),1)]
    report={"requests":requests,"blocks":blocks,"links":links,
            "controls":controls(encode_messages,tok),"fixture_lines":lines}
    print(json_text(report))

if __name__=="__main__":
    main()
