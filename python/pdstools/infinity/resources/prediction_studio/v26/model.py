from typing import TYPE_CHECKING, Any, Literal, overload
from collections.abc import Callable

import polars as pl

from ....internal._pagination import AsyncPaginatedList, PaginatedList
from ....internal._resource import api_method
from ..base import AsyncNotification, ModelAttributes, Notification
from ..base import AsyncModel as AsyncPreviousModel
from ..base import Model as PreviousModel
from ..types import NotificationCategory
from ..v24_2.model import AsyncModel as AsyncModelV24_2
from ..v24_2.model import Model as ModelV24_2


class _ModelV26Mixin:
    """v26 Model business logic — defined once."""

    # Declared for mypy — provided by concrete base classes at runtime
    if TYPE_CHECKING:
        model_id: str
        _a_get: Callable[..., Any]

    @api_method
    async def describe(self) -> ModelAttributes:
        """Fetches details about a model using the V2 API.

        The V2 describe model endpoint provides enhanced model details
        including target labels, alternate labels, monitoring information,
        and predictor information.

        Returns
        -------
        ModelAttributes
            An object containing information about the model.

        """
        endpoint = f"/prweb/api/PredictionStudio/v2/models/{self.model_id}"
        return await self._a_get(endpoint)

    @api_method
    async def get_instances(self) -> list[dict]:
        """Lists the instances of the model.

        Retrieves all instances of the model identified by its model ID.

        Returns
        -------
        list of dict
            A list of model instance dictionaries, each containing
            details about a specific instance of the model.

        """
        endpoint = f"/prweb/api/PredictionStudio/v1/models/{self.model_id}/instances"
        response = await self._a_get(endpoint)
        return response.get("instances", [])

    @api_method
    async def get_notifications_v2(
        self,
        category: str | None = None,
        application: str | None = None,
        page_size: int = -1,
    ) -> list[dict]:
        """Fetches model notifications using the V2 API.

        The V2 API supports additional filtering by application and
        page size compared to V1.

        Parameters
        ----------
        category : str, optional
            The category of notifications to retrieve.
        application : str, optional
            Filter notifications by application name.
        page_size : int, optional
            Size of the page: -1 for all or greater than 0.
            Defaults to -1 (all).

        Returns
        -------
        list of dict
            A list of notification dictionaries.

        """
        endpoint = f"/prweb/api/PredictionStudio/v2/models/{self.model_id}/notifications"
        params: dict[str, Any] = {}
        if category is not None:
            params["category"] = category
        if application is not None:
            params["application"] = application
        if page_size != -1:
            params["pageSize"] = page_size
        response = await self._a_get(endpoint, **params)
        return response.get("notifications", [])


class Model(_ModelV26Mixin, ModelV24_2):
    @overload
    def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: Literal[False] = False,
    ) -> PaginatedList[Notification]: ...

    @overload
    def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: Literal[True] = True,
    ) -> pl.DataFrame: ...

    def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: bool = False,
    ) -> PaginatedList[Notification] | pl.DataFrame:
        """Fetches a list of notifications for a specific model.

        This function retrieves notifications related to a model. You
        can filter these notifications by their category. Optionally,
        the notifications can be returned as a DataFrame for easier
        analysis and visualization.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None, optional
            The category of notifications to retrieve. If not specified,
            all notifications are fetched.
        return_df : bool, default False
            If True, returns the notifications as a DataFrame. Otherwise,
            returns a list.

        Returns
        -------
        PaginatedList[Notification] or polars.DataFrame
            A list of notifications or a DataFrame containing the
            notifications, depending on the value of ``return_df``.

        """
        endpoint = f"prweb/api/PredictionStudio/v1/models/{self.model_id}/notifications"
        if category is None:
            category = "All"

        endpoint = f"{endpoint}?category={category}"
        notifications: PaginatedList[Notification] = PaginatedList(
            Notification,
            self._client,
            "get",
            endpoint,
            _root="notifications",
        )
        if return_df:
            return pl.DataFrame(
                [getattr(notification, "_public_dict", {}) for notification in notifications],
            )
        return notifications


class AsyncModel(_ModelV26Mixin, AsyncModelV24_2):
    async def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: bool = False,
    ) -> AsyncPaginatedList[AsyncNotification] | pl.DataFrame:
        """Fetches a list of notifications for a specific model.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None, optional
            The category of notifications to retrieve. If not specified,
            all notifications are fetched.
        return_df : bool, default False
            If True, returns the notifications as a DataFrame. Otherwise,
            returns a list.

        Returns
        -------
        AsyncPaginatedList[AsyncNotification] or polars.DataFrame
            A list of notifications or a DataFrame containing the
            notifications.

        """
        endpoint = f"prweb/api/PredictionStudio/v1/models/{self.model_id}/notifications"
        if category is None:
            category = "All"

        endpoint = f"{endpoint}?category={category}"
        notifications: AsyncPaginatedList[AsyncNotification] = AsyncPaginatedList(
            AsyncNotification,
            self._client,
            "get",
            endpoint,
            _root="notifications",
        )
        if return_df:
            return await notifications.as_df()
        return notifications
