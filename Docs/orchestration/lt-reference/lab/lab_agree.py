"""Lab only: the invented user agrees to the placeholder terms, so that the pages open."""
import json, urllib.request as u
H = {"Authorization": "Bearer harness-token", "Content-Type": "application/json"}; B = "http://127.0.0.1:55491"
docs = [x for x in json.loads(u.urlopen(B + "/legal/documents").read()) if x["document_type"] in ("terms_of_service", "privacy_policy")]
body = {"accepted_documents": [{"document_type": x["document_type"], "document_version": x["version"]} for x in docs]}
print(u.urlopen(u.Request(B + "/legal/consents", data=json.dumps(body).encode(), headers=H)).read().decode())
