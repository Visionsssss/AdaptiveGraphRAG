"""Bridge only inference calls to an explicitly selected host loopback Ollama."""
import asyncio
import os
from pathlib import Path
import sys

SOCKET = "/link/ollama.sock"
ALLOWED = {b"/api/version", b"/api/tags", b"/api/show", b"/api/chat", b"/api/generate",
           b"/api/embeddings", b"/api/embed", b"/v1/embeddings", b"/v1/chat/completions",
           b"/v1/models", b"/api/ps", b"/"}


async def transfer(reader, writer):
    while data := await reader.read(65536):
        writer.write(data)
        await writer.drain()
    if writer.can_write_eof():
        writer.write_eof()


async def handle(reader, writer):
    upstream = None
    try:
        if sys.argv[1] == "host":
            # One request per connection. Never proxy model management or arbitrary destinations.
            raw = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 15)
            first, *headers = raw.split(b"\r\n")
            method, path, _ = first.split()
            if method not in (b"GET", b"HEAD", b"POST") or path not in ALLOWED:
                writer.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                await writer.drain()
                return
            port = int(sys.argv[2])
            other, upstream = await asyncio.open_connection("127.0.0.1", port)
            keep = [line for line in headers if line and line.split(b":",1)[0].lower()
                    not in (b"host", b"connection", b"authorization", b"cookie")]
            upstream.write(b"\r\n".join([first,*keep,b"Host: 127.0.0.1:"+str(port).encode(),
                                           b"Connection: close",b"",b""]))
            await upstream.drain()
        else:
            other, upstream = await asyncio.open_unix_connection(SOCKET)
        tasks = [asyncio.create_task(transfer(reader, upstream)),
                 asyncio.create_task(transfer(other, writer))]
        try:
            await asyncio.wait(tasks, timeout=600, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.TimeoutError):
        pass
    finally:
        writer.close()
        if upstream:
            upstream.close()


async def main():
    if sys.argv[1] == "host":
        os.umask(0o077)
        Path(SOCKET).unlink(missing_ok=True)
        server = await asyncio.start_unix_server(handle, SOCKET)
    else:
        server = await asyncio.start_server(handle, "0.0.0.0", 11434)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
