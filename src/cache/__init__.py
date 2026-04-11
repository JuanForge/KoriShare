import lmdb
class cache:
    def __init__(self, name: str, size: int = 10 * 1024 * 1024 * 1024) -> None:
        self._db = lmdb.open(
            name,
            map_size=size,
            sync=False,
            metasync=False,
            lock=False
        )
    def write(self, entry: bytes, value: bytes, overwrite: bool = True) -> bool:
        with self._db.begin(write=True) as txn:
            return txn.put(entry, value, dupdata=False, overwrite=overwrite)
    
    def read(self, entry: bytes) -> None|bytes:
        with self._db.begin(write=False) as txn:
            return txn.get(entry, default=None)
    
    def close(self):
        self._db.close()

def main(name: str, size: int) -> None:
    session = cache(name=name, size=size)
    i = 0
    while True:
        session.write(str(i).encode(), ("0" * 400).encode())
        i += 1

if __name__ == "__main__":
    main(input("name: "), int(input("size: ")))