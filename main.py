import os
import sys
import time
import lmdb
import asyncio
import argparse
import traceback

from src import tcp
from src import log
from src import protocol
from src import cache_core

bootstrap:str = "wqfkvi5npuu2vxq7ksacxf2rts7cbohzgossliuoirl6qd7ku72jnead.onion:10413"

class nodes_local:
    def __init__(self, Log: log.log) -> None:
        self._index = set()
        self.cache = cache_core.cache(Log=Log)
    
    def add(self, ip, port) -> None:
        ID = f"_internal_node_{ip}:{port}"
        self.cache.set(ID, (ip, port),TTL=5 * 60)
        
        if not (ip, port) in self._index:
            self._index.add((ip, port))
    
    def getall(self) -> list[tuple[str, int]]:
        nodes = []
        for i in self._index.copy():
            node = self.cache.get(f"_internal_node_{i[0]}:{i[1]}")
            if node:
                nodes.append(node)
            else:
                self._index.remove(i)
        return nodes

async def _signal(to, node: tuple[str, int], proxy: tuple[str, int]|None):
    try:
        sock = tcp.connect((str(to[0]), int(to[1])), proxy=proxy)
        
        sock = await sock.handshake()
        
        client = protocol.protocol(sock)
        await client.apiSignalNode(node[0], node[1])
    except Exception as e:
        print(traceback.format_exc())

async def signalNewNode(node: tuple[str, int], cache: nodes_local, proxy: tuple[str, int]|None):
    for i in cache.getall():
        asyncio.create_task(_signal(to=i, node=node, proxy=proxy))


def parse_addr(addr: str) -> tuple[str, int]:
    try:
        ip, port = addr.rsplit(":", 1)
        return ip, int(port)
    except ValueError:
        raise ValueError(f"Format invalide: {addr}")
def parse_addr_allow_None(addr: str|None) -> tuple[str, int]|None:
    if addr:
        try:
            ip, port = addr.rsplit(":", 1)
            return ip, int(port)
        except ValueError:
            raise ValueError(f"Format invalide: {addr}")
    else:
        return None

async def testnode(ip, port, Log: log.log, proxy: tuple[str, int]|None) -> bool:
    Log.write(f"Test node : {ip}:{port}", "DEBUG")
    try:
        sock = tcp.connect((ip, port), proxy=proxy)
        
        sock = await sock.handshake()
        
        client = protocol.protocol(sock)
        await client.send({"type": "get"})
        if (await client.recv())["status"] == True:
            sock.close()
            return True
        else:
            sock.close()
            return False
    except Exception as e:
        Log.write(traceback.format_exc(), "ERROR")
        return False

async def handle_client(listen: tuple[str, int], conn: tcp._conn, Log: log.log, proxy: tuple[str, int]|None, cache: nodes_local):
    try:
        Log.write(f"Client connected: {conn.addr}", "INFO")
        conn.settimeout(5)
        
        client = protocol.protocol(conn)
        
        data = await client.recv()
        
        Log.write(f"{conn.addr} - recv : {data}", "DEBUG")
        
        if data["type"] == "signal-node":
            conn.close()
            if not data["public"] in [f"{listen[0]}:{listen[1]}"]:
                Log.write(f"New node discovered : {data["public"]}", "DEBUG")
                ip, port = data["public"]
                
                valid = await testnode(ip, port, Log, proxy)
                if valid == True:
                    Log.write(f"New node discovered is valid: {data["public"]}", "DEBUG")
                    cache.add(ip, port)
                    await signalNewNode(node=(ip, port), cache=cache, proxy=proxy)
        
        elif data["type"] == "get":
            await client.send({"status": True})
        else:
            Log.write(f"type unknown : {data}", "DEBUG")
    except protocol.errors.BlockSizeNone:
        pass
    except Exception as e:
        Log.write(traceback.format_exc(), "ERROR")
    finally:
        Log.write(f"Client disconnected: {conn.addr}", "INFO")
        conn.close()

async def node(ip: str, port: int, Log: log.log, proxy: tuple[str, int]|None) -> None:
    s = tcp.listen((ip, port))
    nodes = nodes_local(Log=Log.title("cache"))
    print(f"\033[42mThe node is listening: {ip}:{port}\033[0m")
    while True:
        client = await s.accept()
        asyncio.create_task(handle_client(listen=(ip, port), conn=client, Log=Log, proxy=proxy, cache=nodes))


async def discovery(public: tuple[str, int], bootstrap: tuple[str, int], proxy: tuple[str, int]|None, no_bootstrap: bool) -> None:
    sock = tcp.connect(bootstrap, proxy=proxy)
    
    sock = await sock.handshake()
    
    client = protocol.protocol(sock)
    
    await client.send({"type": "signal-node", "public": public})
    sock.close()


async def app(ip: str, port: int, Log: log.log, proxy: tuple[str, int]|None, public: tuple[str, int], bootstrap: tuple[str, int], no_bootstrap: bool) -> None:
    t0 = asyncio.create_task(node(ip=ip, port=port, Log=Log, proxy=proxy))
    tasks = [t0]
    
    await asyncio.sleep(1)
    if not no_bootstrap:
        t1 = asyncio.create_task(discovery(public=public, bootstrap=bootstrap, proxy=proxy, no_bootstrap=no_bootstrap))
        tasks.append(t1)
    
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        raise
    except Exception:
        Log.write(traceback.format_exc(), "CRITICAL")
    Log.write("ERROR NOT HANDLED", "CRITICAL")

def main() -> None:
    threads = []
    
    Log = log.log("DEBUG")
    try:
        parser = argparse.ArgumentParser(allow_abbrev=False)
        
        parser.add_argument("--bind", default="0.0.0.0", help="Node listening address.")
        parser.add_argument("--port", type=int, default=10413, help="Listening port of the node.")
        parser.add_argument("--bootstrap", default=bootstrap, help="Bootstrap node to join the network (e.g. .onion:10413).")
        parser.add_argument("--no-bootstrap", action="store_true", help="Only for developers.")
        parser.add_argument("--public", help="Public address (IP:port or .onion:port).")
        parser.add_argument("--proxy", help="Proxy URL (e.g. 127.0.0.1:9050)")
        parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], help="Set logging level.")
        parser.add_argument("--uvloop", action="store_true", help="Use uvloop.")
        parser.add_argument("--test", action="store_true", help="Perform a self-test.")
        parser.add_argument("--reload", action="store_true", help="Enable auto-reload on file changes (development mode only).")
        
        args, unknown = parser.parse_known_args()
        
        if unknown:
            for i in unknown:
                Log.write(f"Unknown : {i}", "CRITICAL")
            sys.exit(67)
        
        Log.level(args.log_level)
        Log.write("args : " + "".join(f"--{k} {v}, " for k, v in vars(args).items() if v is not None), "DEBUG")
        
        if args.reload: Log.write("--reload is for development only. Do not use in production.", "WARNING")
        if not args.public:
            Log.write("--public is required to make the node accessible from the network.", "CRITICAL")
            sys.exit(150)
        
        if args.uvloop:
            try:
                import uvloop # type: ignore
                asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
            except ImportError:
                Log.write(traceback.format_exc(), "DEBUG")
                Log.write("uvloop is not available", "CRITICAL")
                sys.exit(160)
        
        if not args.test:
            asyncio.run(app(ip=args.bind,
                            port=args.port,
                            Log=Log,
                            proxy=parse_addr_allow_None(args.proxy),
                            public=parse_addr(args.public),
                            bootstrap=args.bootstrap,
                            no_bootstrap=args.no_bootstrap))
            # try:
            #     thread = threading.Thread(target=node, args=(args.host, args.port, Log.title("node")), daemon=True)
            #     thread.start()
            #     threads.append(thread)
            #     while True:
            #         time.sleep(1)
            # except KeyboardInterrupt:
            #     Log.write("CTRL + C", "DEBUG")
        else:
            Log.write(f"PID : {os.getpid()}", "WARNING")
            
            start_time = time.monotonic()
            
            for i in [(tcp.main, "tcp"),
                      (protocol.main, "protocol")
                    ]:
                Log.write(f"Test : {i[1]}...", "WARNING")
                i[0]()
                print(f"\033[42m{i[1]} seems good.\033[0m")
            
            Log.write(f"time for the autotest : {time.monotonic() - start_time}s", "WARNING")
            print("\033[42mEverything seems good.\033[0m")
    except KeyboardInterrupt:
        Log.write("CTRL + C", "CRITICAL")

if __name__ == "__main__":
    main()
    sys.exit()
    try:
        cache.main("_cache", size=10 * 1024 * 1024 * 1024)
    except KeyboardInterrupt:
        pass
    except lmdb.InvalidError:
        print("sus")
    #Cache = cache.cache("_cache", size=10 * 1024 * 1024 * 1024)