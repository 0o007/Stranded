import concurrent.futures
import threading

from stranded.s.execution import schedule, thread_pool


def test_runs_nothing_until_called() -> None:
    called_list: list[int] = []

    def record() -> int:
        called_list.append(1)
        return 1

    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        f = schedule.T(executor_t=thread_pool.T(thread_pool_executor))(record)
        assert called_list == []
        assert f() == 1
        assert called_list == [1]


def test_runs_f_through_a_thread_pool_executor() -> None:
    with concurrent.futures.ThreadPoolExecutor() as thread_pool_executor:
        f = schedule.T(executor_t=thread_pool.T(thread_pool_executor))(threading.get_ident)
        assert f() != threading.get_ident()
