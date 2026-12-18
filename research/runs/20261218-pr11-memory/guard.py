from pathlib import Path
src=Path('run.py').read_text()
guard='''assert old["billing_verified"] and old["cost_usd"]==0
        if old["status"]!="COMPLETED":
            assert old["stop_reason"]=="request_budget_exhausted" and old["request_count"]==plan["max_requests"]
            assert old["wire_verified"] and old["prefix_verified"] and old["source_unchanged"] and old["facts"]["correlated"]
            assert all(t["http"]==200 and t["delivery"]=="WRITTEN" and t["stream_done"] and not t["truncated"] and t["finish"]=="tool_calls" for t in old["turns"])'''
Path('continue_series.py').write_text(src.replace('assert old["status"]=="COMPLETED" and old["billing_verified"] and old["cost_usd"]==0',guard))
