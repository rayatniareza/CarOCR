"""Private loopback-only read-only classification review server."""
import argparse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import secrets
from urllib.parse import unquote,urlsplit
from urllib.request import build_opener,ProxyHandler
import webbrowser


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--port",type=int,default=8881)
    parser.add_argument("--open-browser",action="store_true")
    args=parser.parse_args()
    root=args.root.resolve()
    if not (root/"index.html").is_file():raise ValueError("Completed review required")
    token_file=root/"local-access-token.txt"
    if not token_file.exists():
        with token_file.open("x",encoding="ascii") as file:file.write(secrets.token_urlsafe(32))
    prefix="/classification/"+token_file.read_text(encoding="ascii").strip()+"/"
    origin=f"http://127.0.0.1:{args.port}"
    if args.open_browser:
        try:
            with build_opener(ProxyHandler({})).open(origin+prefix,timeout=2) as response:
                running=response.headers.get("X-Classification-Review")==root.name
            if running:
                webbrowser.open(origin+prefix);print("Opened existing classification review.",flush=True);return
        except OSError:pass

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_):pass
        def do_GET(self):
            if self.headers.get("Host")!=f"127.0.0.1:{args.port}" or self.headers.get("Sec-Fetch-Site")=="cross-site":
                self.send_error(404);return
            path=urlsplit(self.path).path
            if not path.startswith(prefix):self.send_error(404);return
            suffix=unquote(path[len(prefix):])
            if not suffix or suffix.endswith("/"):suffix+="index.html"
            target=(root/suffix).resolve()
            types={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",
                   ".json":"application/json; charset=utf-8",".png":"image/png",".jpg":"image/jpeg"}
            if not target.is_relative_to(root) or not target.is_file() or target.suffix not in types:
                self.send_error(404);return
            body=target.read_bytes()
            self.send_response(200)
            for k,v in {"Content-Type":types[target.suffix],"Content-Length":str(len(body)),
                        "Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer",
                        "X-Frame-Options":"DENY","X-Classification-Review":root.name}.items():self.send_header(k,v)
            self.end_headers();self.wfile.write(body)
    server=ThreadingHTTPServer(("127.0.0.1",args.port),Handler);server.daemon_threads=True
    print("Private classification review: "+origin+prefix,flush=True)
    if args.open_browser:webbrowser.open(origin+prefix)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()


if __name__=="__main__":main()
