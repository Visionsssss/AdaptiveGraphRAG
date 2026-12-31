import http.client
import os

conn = http.client.HTTPConnection("127.0.0.1", 8765, timeout=3)
conn.request("GET", "/", headers={"Host": "127.0.0.1:" + os.environ["AGR_PORT"]})
if conn.getresponse().status != 200:
    raise SystemExit(1)
