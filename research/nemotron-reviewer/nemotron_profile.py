"""Isolated NVIDIA JSON-mode experiment; reuse the existing no-tool transport."""
import json
from cpu_transport import NIMLightningHandler


class JSONReviewHandler(NIMLightningHandler):
    def provider_payload(self, native):
        wire = json.loads(super().provider_payload(native))
        wire['response_format'] = {'type':'json_object'}
        return json.dumps(wire).encode()
