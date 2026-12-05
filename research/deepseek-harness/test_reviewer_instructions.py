import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from workspace_stdio import dispatch
from graph_stdio import dispatch_graph


class InstructionsTests(unittest.TestCase):
    def test_instruction_contracts_are_specific_to_tool_surface(self):
        init={'method':'initialize','params':{'protocolVersion':'2025-11-25'}}
        for server,expected,excluded in ((dispatch,'search','impact'),(dispatch_graph,'impact','search')):
            instructions=server(init,None)['instructions']
            self.assertIn(expected,instructions)
            self.assertNotIn(excluded,instructions)
            self.assertIn('UNKNOWN',instructions)
            self.assertIn('counterevidence',instructions)
            self.assertLess(len(instructions.encode()),2000)

    def test_frozen_packet_preserved_and_no_freeform_query(self):
        from historical_impact import materialize, query_packet, dispatch_packet
        packet=Path(__file__).resolve().parent.parent/'runs/20261130-reviewer-symbol-context/input.json'
        expected=json.loads(packet.read_text())
        with TemporaryDirectory() as d:
            db=Path(d)/'packet.db'
            materialize(db,packet)
            before=db.read_bytes()
            self.assertEqual(query_packet(db,'impact',{}),[expected])
            for name,args in (('sql',{'query':'select 1'}),('impact',{'path':'gold-anchors.json'})):
                self.assertTrue(dispatch_packet({'method':'tools/call','params':{'name':name,'arguments':args}},db)['isError'])
            self.assertEqual(db.read_bytes(),before)
            altered=Path(d)/'altered.json';altered.write_text('{}')
            with self.assertRaises(ValueError):
                materialize(Path(d)/'other.db',altered)

    def test_wire_requires_attributed_system_instructions(self):
        from historical_impact import GUIDANCE
        from workspace_keyless import check_instructions
        section='### MCP server: evidence\n\n'+GUIDANCE
        check_instructions([{'role':'system','content':section}],GUIDANCE)
        for messages in ([{'role':'user','content':section}],
                         [{'role':'system','content':GUIDANCE}],
                         [{'role':'system','content':section+section}]):
            with self.assertRaises(ValueError):
                check_instructions(messages,GUIDANCE)
