"""A pretend img.tinfoil.io for the tests. The title number decides how it behaves. /questions tells what it was asked."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PICTURE = b"\xff\xd8\xff\xe0" + bytes(range(256)) * 40 + b"\xff\xd9"
questions, late = [], set()


class Tinfoil(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def answer(self, status, kind, body, announce=None):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body) if announce is None else announce))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        if self.path == "/questions":
            return self.answer(200, "application/json", json.dumps(questions).encode())
        questions.append({"method": self.command, "path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}})
        title = self.path.strip("/").split("/")[0]
        if title == "0100000000002000" and self.path not in late:  # no picture at first, there is one the next time
            late.add(self.path)
            return self.answer(404, "application/json", b'{"error":"Not found"}')
        if title == "0100000000003000":  # a page where the picture should be, as some public networks do it
            return self.answer(200, "text/html", b"<html>Please sign in</html>")
        if title == "0100000000004000":  # the connection breaks off in the middle
            self.answer(200, "image/jpeg", PICTURE[:5000], announce=len(PICTURE))
            self.wfile.flush()
            self.close_connection = True
            return self.connection.close()
        if title == "0100000000005000":  # no size announced
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for k in range(0, len(PICTURE), 3000):
                part = PICTURE[k:k + 3000]
                self.wfile.write(b"%x\r\n%s\r\n" % (len(part), part))
            return self.wfile.write(b"0\r\n\r\n")
        if title == "0100000000006000":
            time.sleep(2)
        if title == "0100000000007000" and self.command == "HEAD":  # a HEAD answer without a size
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            return None
        if title.startswith("01"):
            return self.answer(200, "image/jpeg", PICTURE)
        return self.answer(200, "text/plain", b"something else")

    do_HEAD = do_GET

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("", 80), Tinfoil)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Event().wait()
