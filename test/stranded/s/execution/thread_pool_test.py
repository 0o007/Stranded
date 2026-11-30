import concurrent.futures
import threading

import pytest

from stranded.s.execution import thread_pool


def fail() -> int:
    raise ValueError


def test_runs_f_on_a_pool_thread() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        assert thread_pool.T(thread_pool_executor)(threading.get_ident) != threading.get_ident()


def test_raises_what_f_raises() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        with pytest.raises(ValueError):
            thread_pool.T(thread_pool_executor)(fail)
