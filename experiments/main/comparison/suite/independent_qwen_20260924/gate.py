#!/usr/bin/env python3
"""Protocol-only recorder; no task knowledge, answer repair or tool execution."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0,str(Path(__file__).resolve().parent.parent / "single_task_checkstyle"))
from response_bridge import to_chat, response_events


def serve(output,port):
    output.mkdir(parents=True,exist_ok=False)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    count=0
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            nonlocal count
            count+=1;key=f"{count:04d}"
            def save(suffix,value):
                (output / (key+suffix)).write_text(json.dumps(value,indent=2)+"\n")
            started=time.perf_counter()
            body=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            save("_request.json",body)
            save("_endpoint.json",dict(path=self.path))
            try:
                if self.path!="/v1/responses":
                    raise ValueError("Unsupported protocol endpoint: "+self.path)
                body["max_output_tokens"]=min(body.get("max_output_tokens") or 8192,8192)
                body["temperature"]=0
                forwarded=to_chat(body)
                forwarded.update(model="qwen3-8b-local",chat_template_kwargs={"enable_thinking":False})
                save("_forwarded.json",forwarded)
                req=urllib.request.Request("http://127.0.0.1:18841/v1/chat/completions",
                    data=json.dumps(forwarded).encode(),headers={"Content-Type":"application/json"})
                with opener.open(req,timeout=600) as response:
                    backend=json.load(response)
                save("_backend.json",backend)
                payload=response_events(backend);status=200;content_type="text/event-stream"
            except urllib.error.HTTPError as exc:
                payload=exc.read();status=exc.code;content_type="application/json"
            except (ValueError,KeyError,OSError) as exc:
                payload=json.dumps({"error":str(exc)}).encode();status=502;content_type="application/json"
            (output / (key+"_response.txt")).write_bytes(payload)
            save("_status.json",dict(http_status=status,seconds=time.perf_counter()-started))
            self.send_response(status);self.send_header("Content-Type",content_type)
            self.send_header("Content-Length",str(len(payload)));self.send_header("Connection","close")
            self.end_headers()
            try:self.wfile.write(payload);self.wfile.flush()
            except (BrokenPipeError,ConnectionResetError):pass
            self.close_connection=True
    HTTPServer(("127.0.0.1",port),Handler).serve_forever()


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
    p.add_argument("--port",type=int,default=18842)
    a=p.parse_args();serve(a.output,a.port)
