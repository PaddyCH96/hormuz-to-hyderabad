from abc import ABC, abstractmethod
from typing import Generic, TypeVar

import pandas as pd

T = TypeVar("T")


class Repository(ABC, Generic[T]):

    @abstractmethod
    def load_all(self) -> pd.DataFrame:
        ...

    @abstractmethod
    def load_by_date_range(self, start: str, end: str) -> pd.DataFrame:
        ...
