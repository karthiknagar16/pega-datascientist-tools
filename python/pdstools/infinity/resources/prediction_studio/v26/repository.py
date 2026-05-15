from ..v24_2 import Repository as RepositoryPrevious
from ..v24_2.repository import AsyncRepository as AsyncRepositoryPrevious


class _RepositoryV26Mixin:
    """v26 Repository data — defined once."""

    def __init__(
        self,
        client,
        type,
        repository_name,
        bucket_name,
        root_path,
        datamart_export_location,
    ):
        super().__init__(
            client=client,
            type=type,
            repository_name=repository_name,
            bucket_name=bucket_name,
            root_path=root_path,
            datamart_export_location=datamart_export_location,
        )


class Repository(_RepositoryV26Mixin, RepositoryPrevious):
    pass


class AsyncRepository(_RepositoryV26Mixin, AsyncRepositoryPrevious):
    pass
