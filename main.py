import os
import sys
import time
import lmdb
import asyncio
import argparse
import threading

from src import tcp
from src import log
from src import cache
from src import protocol

bootstrap:str = "wqfkvi5npuu2vxq7ksacxf2rts7cbohzgossliuoirl6qd7ku72jnead.onion:10413"


async def handle_client(conn, addr, Log, loop):
    Log.write(f"Client connected: {addr}", "INFO")
    
    while True:
        data = await loop.sock_recv(conn, 4096)
        if not data:
            break
        
        print(f"Received: {data}")
        # await loop.sock_sendall(conn, b"ok")
    
    conn.close()
    Log.write(f"Client disconnected: {addr}", "INFO")
'''
def node(ip: str, port: int, Log: log.log) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((ip, port))
        s.listen()
        Log.write(f"Listen : {ip}:{port}", "INFO")
        conn, addr = s.accept()
        user = protocol.protocol(conn)
        while True:
            data = user.recv()
            print(f"Received: {data}")
            #user.send({"status": True})

def node(ip: str, port: int, Log):
    asyncio.run(node_async(ip, port, Log))
'''
def main():
    threads = []
    
    Log = log.log("DEBUG")
    try:
        parser = argparse.ArgumentParser(allow_abbrev=False)
        
        parser.add_argument("--bind", default="0.0.0.0", help="Node listening address.")
        parser.add_argument("--port", type=int, default=10413, help="Listening port of the node.")
        parser.add_argument("--bootstrap", default=bootstrap, help="Bootstrap node to join the network.")
        parser.add_argument("--public", help="Public address (IP:port or .onion:port).")
        parser.add_argument("--proxy", help="Proxy URL (e.g. 127.0.0.1:9050)")
        parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], help="Set logging level.")
        parser.add_argument("--test", action="store_true", help="Perform a self-test.")
        
        args, unknown = parser.parse_known_args()
        
        if unknown:
            for i in unknown:
                Log.write(f"Unknown : {i}", "CRITICAL")
            sys.exit(67)
        
        Log.write("args : " + "".join(f"--{k} {v}, " for k, v in vars(args).items() if v is not None), "DEBUG")
        Log.level(args.log_level)
        
        if not args.test:
            pass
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