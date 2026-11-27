"""Disco local."""

import os
from collections.abc import Iterator
from typing import BinaryIO

from src.shared.kernel.files import IFileSystem


class LocalFileSystem(IFileSystem):
    def exists(self, path: str) -> bool:
        return os.path.exists(path)

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def size(self, path: str) -> int:
        return os.path.getsize(path)

    def walk(self, path: str) -> Iterator[tuple[str, list[str], list[str]]]:
        return os.walk(path)

    def remove(self, path: str) -> None:
        os.remove(path)

    def open_read(self, path: str) -> BinaryIO:
        return open(path, "rb")
