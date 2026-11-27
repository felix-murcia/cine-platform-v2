"""Puerto de acceso al disco para las capas interiores."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from typing import BinaryIO


class IFileSystem(ABC):
    @abstractmethod
    def exists(self, path: str) -> bool: ...

    @abstractmethod
    def is_file(self, path: str) -> bool: ...

    @abstractmethod
    def size(self, path: str) -> int: ...

    @abstractmethod
    def walk(self, path: str) -> Iterator[tuple[str, list[str], list[str]]]:
        """Recorre el árbol como `(carpeta, subcarpetas, ficheros)`."""

    @abstractmethod
    def remove(self, path: str) -> None: ...

    @abstractmethod
    def open_read(self, path: str) -> BinaryIO: ...
