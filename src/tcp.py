import asyncio
import traceback

import socket as sock

from python_socks import ProxyType
from python_socks.async_.asyncio import Proxy

# sock.socket.settimeout()

class _conn:
    def __init__(self, conn: sock.socket, addr: tuple[str, int] | tuple[str, int, int, int]) -> None:
        self.conn = conn
        self.addr = addr
        self.timeout = None
        
        self.loop = asyncio.get_running_loop()
    
    async def recv(self, bufsize: int) -> bytes:
        async with asyncio.timeout(self.timeout):
            return await self.loop.sock_recv(self.conn, bufsize)
    
    async def sendall(self, data: bytes) -> None:
        async with asyncio.timeout(self.timeout):
            await self.loop.sock_sendall(self.conn, data)
    
    def settimeout(self, value: float | int | None) -> None:
        self.timeout = value
    
    def close(self) -> None:
        try:
            try:
                self.conn.shutdown(sock.SHUT_RDWR)
            except OSError:
                pass
            self.conn.close()
        except Exception as e:
            print(traceback.format_exc())

class listen:
    def __init__(self, address: tuple) -> None:
        s = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
        s.setsockopt(sock.SOL_SOCKET, sock.SO_REUSEADDR, 1)
        s.bind(tuple(address))
        s.listen()
        s.setblocking(False)
        self.sock = s
    
    async def accept(self) -> _conn:
        conn, addr = await asyncio.get_running_loop().sock_accept(self.sock)
        conn.setblocking(False)
        return _conn(conn=conn, addr=addr)

class connect:
    def __init__(self, address: tuple, proxy: tuple[str, int]|None = None) -> None:
        """
        proxy only SOCKS5 type proxy
        """
        self.proxy = None
        self.address = address
        self.loop = asyncio.get_running_loop()
        
        if not proxy:
            s = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
            s.setblocking(False)
            self.sock = s
        else:
            self.proxy = Proxy(
                proxy_type=ProxyType.SOCKS5,
                host=proxy[0],
                port=proxy[1],
                rdns=True  
            )
    
    async def handshake(self, timeout: float|int = 5) -> _conn:
        if self.proxy:
            return _conn(
                await self.proxy.connect(self.address[0], dest_port=self.address[1], timeout=timeout),
                addr=self.address
            )
        else:
            await asyncio.wait_for(
                self.loop.sock_connect(self.sock, self.address),
                timeout=timeout
            )
            return _conn(conn=self.sock, addr=self.address)


def main():
    import io
    import time
    from http.client import HTTPResponse
    
    HOST = "ipinfo.io" # ipinfo.io | 198.51.100.173
    
    async def client(STOP):
        while not STOP[0]:
            print("test...")
            await asyncio.sleep(0.025)
        else:
            print("STOP !")
    
    async def server(STOP, proxy: tuple|None = None):
        request = (
            b'GET /json HTTP/1.1\r\n'
            b'Host: ipinfo.io\r\n'
            b'Connection: close\r\n\r\n'
        )
        
        print("connect...")
        sock = connect((HOST, 80), proxy=proxy)
        print("handshake...")
        sock = await sock.handshake(4)
        
        print("sendall...")
        await sock.sendall(bytes(request))
        
        print("recv...")
        print(await sock.recv(1024 * 1024))
        
        STOP[0] = True
    async def main():
        print(str("=" * 10) + "Test without proxy" + str("=" * 10))
        STOP = [False]
        await asyncio.gather(
            client(STOP),
            server(STOP)
        )
        
        print(str("=" * 10) + "Test with proxy" + str("=" * 10))
        STOP = [False]
        await asyncio.gather(
            client(STOP),
            server(STOP, proxy=("127.0.0.1", 9050))
        )
    asyncio.run(main())

if __name__ == "__main__":
    main()