from typing import TYPE_CHECKING, Any, Literal, overload
from collections.abc import Callable

import polars as pl

from ....internal._pagination import AsyncPaginatedList, PaginatedList
from ....internal._resource import api_method
from ..base import AsyncNotification, Notification
from ..types import NotificationCategory
from ..v24_2 import AsyncPredictionStudio as AsyncPredictionStudioPrevious
from ..v24_2 import PredictionStudio as PredictionStudioPrevious
from .datamart_export import AsyncDatamartExport, DatamartExport
from .model import AsyncModel, Model
from .prediction import AsyncPrediction, Prediction
from .repository import AsyncRepository, Repository


class _PredictionStudioV26Mixin:
    """v26 PredictionStudio business logic — shared parts."""

    # Declared for mypy — provided by concrete base classes at runtime
    if TYPE_CHECKING:
        _a_get: Callable[..., Any]
        _a_post: Callable[..., Any]

    version: str = "26"

    @api_method
    async def get_settings(self) -> dict:
        """Gets Prediction Studio settings information.

        Returns
        -------
        dict
            A dictionary containing the Prediction Studio settings.

        """
        endpoint = "/prweb/api/PredictionStudio/v1/settings"
        return await self._a_get(endpoint)

    @api_method
    async def get_reports(
        self,
        page_size: int = -1,
    ) -> list[dict]:
        """Fetches a list of reports from Prediction Studio.

        Returns a list of reports that are part of the user's application(s).

        Parameters
        ----------
        page_size : int, optional
            Size of the page: -1 for all or greater than 0.
            Defaults to -1 (all).

        Returns
        -------
        list of dict
            A list of report dictionaries.

        """
        endpoint = "/prweb/api/PredictionStudio/v1/reports"
        response = await self._a_get(endpoint, pageSize=page_size)
        return response.get("reports", [])

    @api_method
    async def get_notifications_v2(
        self,
        category: str | None = None,
        application: str | None = None,
        page_size: int = -1,
    ) -> list[dict]:
        """Fetches Prediction Studio notifications using the V2 API.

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
        endpoint = "/prweb/api/PredictionStudio/v2/notifications"
        params: dict[str, Any] = {}
        if category is not None:
            params["category"] = category
        if application is not None:
            params["application"] = application
        if page_size != -1:
            params["pageSize"] = page_size
        response = await self._a_get(endpoint, **params)
        return response.get("notifications", [])

    @api_method
    async def set_response(
        self,
        subject_id: str,
        responses: list[dict[str, str]],
    ) -> str:
        """Sets a response to decisions for a subject over the last 100 days.

        Calls ``POST /v2/decisions/subject/{subjectID}`` to record
        responses for decisions made by the given subject.

        Parameters
        ----------
        subject_id : str
            The subject identifier for the decision.
        responses : list of dict
            A list of response dictionaries. Each dictionary should
            contain at least an ``outcome`` key with the response value.

        Returns
        -------
        str
            The API response confirming the operation.

        """
        endpoint = f"/prweb/api/PredictionStudio/v2/decisions/subject/{subject_id}"
        data: dict[str, Any] = {"responses": responses}
        return await self._a_post(endpoint, data=data)

    @api_method
    async def set_response_by_interaction(
        self,
        interaction_id: str,
        subject_id: str,
        responses: list[dict[str, str]],
    ) -> str:
        """Sets a response to a specific decision identified by interaction ID.

        Calls ``POST /v2/decisions/{interactionID}/subject/{subjectID}``
        to record a response to a specific decision.

        Parameters
        ----------
        interaction_id : str
            The identifier for the decision (returned by execute call).
        subject_id : str
            The subject identifier for the decision.
        responses : list of dict
            A list of response dictionaries. Each dictionary should
            contain at least an ``outcome`` key with the response value.

        Returns
        -------
        str
            The API response confirming the operation.

        """
        endpoint = f"/prweb/api/PredictionStudio/v2/decisions/{interaction_id}/subject/{subject_id}"
        data: dict[str, Any] = {"responses": responses}
        return await self._a_post(endpoint, data=data)


# -- Concrete sync class -----------------------------------------------------


class PredictionStudio(_PredictionStudioV26Mixin, PredictionStudioPrevious):
    version: str = "26"

    def repository(self) -> Repository:
        """Gets information about the repository from Prediction Studio.

        Returns
        -------
        Repository
            A simple object with the repository's details, ready to use.

        """
        endpoint = "/prweb/api/PredictionStudio/v3/predictions/repository"
        response = self._client.get(endpoint)
        return Repository(
            client=self._client,
            repository_name=response["repositoryName"],
            type=response["repositoryType"],
            bucket_name=response["bucketName"],
            root_path=response["rootPath"],
            datamart_export_location=response["datamartExportLocation"],
        )

    @overload
    def list_models(
        self,
        return_df: Literal[False] = False,
    ) -> PaginatedList[Model]: ...

    @overload
    def list_models(self, return_df: Literal[True]) -> pl.DataFrame: ...

    def list_models(
        self,
        return_df: bool = False,
    ) -> PaginatedList[Model] | pl.DataFrame:
        """Fetches a list of all models from Prediction Studio using V2 API.

        Parameters
        ----------
        return_df : bool, optional
            Set to True to get the results as a DataFrame. By default False.

        Returns
        -------
        PaginatedList[Model] or polars.DataFrame
            Returns a list of models or a DataFrame with model information.

        """
        endpoint = "/prweb/api/PredictionStudio/V2/models"
        pages: PaginatedList[Model] = PaginatedList(
            Model,
            self._client,
            "get",
            endpoint,
            _root="models",
        )
        if not return_df:
            return pages
        return pl.DataFrame([mod._public_dict for mod in pages])

    @overload  # type: ignore[override]
    def list_predictions(
        self,
        return_df: Literal[False] = False,
    ) -> PaginatedList[Prediction]: ...

    @overload
    def list_predictions(self, return_df: Literal[True]) -> pl.DataFrame: ...

    def list_predictions(
        self,
        return_df: bool = False,
    ) -> PaginatedList[Prediction] | pl.DataFrame:
        """Fetches a list of all predictions from Prediction Studio using V3 API.

        Parameters
        ----------
        return_df : bool, optional
            Set to True to get the results as a DataFrame. By default False.

        Returns
        -------
        PaginatedList[Prediction] or polars.DataFrame
            Returns a list of predictions or a DataFrame.

        """
        endpoint = "/prweb/api/PredictionStudio/V3/predictions"
        pages: PaginatedList[Prediction] = PaginatedList(
            Prediction,
            self._client,
            "get",
            endpoint,
            _root="predictions",
        )
        if not return_df:
            return pages
        return pl.DataFrame([pred._public_dict for pred in pages])

    def get_prediction(
        self,
        prediction_id: str | None = None,
        label: str | None = None,
        **kwargs,
    ) -> Prediction:
        """Finds and returns a specific prediction from Prediction Studio.

        Parameters
        ----------
        prediction_id : str, optional
            The unique ID of the prediction.
        label : str, optional
            The label of the prediction.
        **kwargs : dict, optional
            Other details to narrow down the search.

        Returns
        -------
        Prediction
            The prediction that matches your search criteria.

        Raises
        ------
        ValueError
            If no prediction_id or label is provided, or if no matching
            prediction is found.

        """
        uniques = kwargs if kwargs else {}
        if prediction_id:
            uniques["prediction_id"] = prediction_id
        if label:
            uniques["label"] = label
        if not uniques:
            raise ValueError(
                "Please provide a prediction_id or label to search for."
            )
        result = self.list_predictions().get(**uniques)  # type: ignore[call-overload]
        if result is None:
            raise ValueError(
                f"No prediction found matching {uniques}. "
                "Use list_predictions(return_df=True) to see available predictions."
            )
        return result

    def get_model(
        self,
        model_id: str | None = None,
        label: str | None = None,
        **kwargs,
    ) -> Model:
        """Finds and returns a specific model from Prediction Studio.

        Parameters
        ----------
        model_id : str, optional
            The unique ID of the model.
        label : str, optional
            The label of the model.
        **kwargs : dict, optional
            Other details to help find the model.

        Returns
        -------
        Model
            The model that matches your search.

        Raises
        ------
        ValueError
            If no model_id or label is provided, or if no matching
            model is found.

        """
        uniques = kwargs if kwargs else {}
        if model_id:
            uniques["model_id"] = model_id.upper()
        if label:
            uniques["label"] = label
        if not uniques:
            raise ValueError(
                "Please provide a model_id or label to search for."
            )
        result = self.list_models().get(**uniques)  # type: ignore[call-overload]
        if result is None:
            raise ValueError(
                f"No model found matching {uniques}. "
                "Use list_models(return_df=True) to see available models."
            )
        return result

    def trigger_datamart_export(self) -> DatamartExport:
        """Initiates an export of model data to the Repository.

        Returns
        -------
        DatamartExport
            An object with information about the data export process.

        """
        from ....internal._exceptions import NoMonitoringExportError, PegaException

        endpoint = "/prweb/api/PredictionStudio/v1/datamart/export"
        try:
            response = self._client.post(endpoint)
        except NoMonitoringExportError as e:
            raise e
        except PegaException as e:
            raise ValueError(
                "Error while triggering data mart export" + str(e),
            ) from e
        if response is None:
            response = {}
        return DatamartExport(client=self._client, **response)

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
        """Fetches a list of notifications from Prediction Studio.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None, optional
            The category of notifications to retrieve.
        return_df : bool, default False
            If True, returns the notifications as a DataFrame.

        Returns
        -------
        PaginatedList[Notification] or polars.DataFrame
            A list of notifications or a DataFrame.

        """
        endpoint = "prweb/api/PredictionStudio/v1/notifications"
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
                [notification._public_dict for notification in notifications],
            )
        return notifications


# -- Concrete async class ----------------------------------------------------


class AsyncPredictionStudio(_PredictionStudioV26Mixin, AsyncPredictionStudioPrevious):
    version: str = "26"

    async def repository(self) -> AsyncRepository:
        """Gets information about the repository from Prediction Studio.

        Returns
        -------
        AsyncRepository
            A simple object with the repository's details.

        """
        endpoint = "/prweb/api/PredictionStudio/v3/predictions/repository"
        response = await self._a_get(endpoint)
        return AsyncRepository(
            client=self._client,
            repository_name=response["repositoryName"],
            type=response["repositoryType"],
            bucket_name=response["bucketName"],
            root_path=response["rootPath"],
            datamart_export_location=response["datamartExportLocation"],
        )

    async def list_models(
        self,
        return_df: bool = False,
    ) -> AsyncPaginatedList[AsyncModel] | pl.DataFrame:
        """Fetches a list of all models from Prediction Studio using V2 API.

        Parameters
        ----------
        return_df : bool, optional
            Set to True to get the results as a DataFrame.

        Returns
        -------
        AsyncPaginatedList[AsyncModel] or polars.DataFrame

        """
        endpoint = "/prweb/api/PredictionStudio/V2/models"
        pages: AsyncPaginatedList[AsyncModel] = AsyncPaginatedList(
            AsyncModel,
            self._client,
            "get",
            endpoint,
            _root="models",
        )
        if not return_df:
            return pages
        return await pages.as_df()

    async def list_predictions(  # type: ignore[override]
        self,
        return_df: bool = False,
    ) -> AsyncPaginatedList[AsyncPrediction] | pl.DataFrame:
        """Fetches a list of all predictions from Prediction Studio using V3 API.

        Parameters
        ----------
        return_df : bool, optional
            Set to True to get the results as a DataFrame.

        Returns
        -------
        AsyncPaginatedList[AsyncPrediction] or polars.DataFrame

        """
        endpoint = "/prweb/api/PredictionStudio/V3/predictions"
        pages: AsyncPaginatedList[AsyncPrediction] = AsyncPaginatedList(
            AsyncPrediction,
            self._client,
            "get",
            endpoint,
            _root="predictions",
        )
        if not return_df:
            return pages
        return await pages.as_df()

    async def get_prediction(
        self,
        prediction_id: str | None = None,
        label: str | None = None,
        **kwargs,
    ) -> AsyncPrediction:
        """Finds and returns a specific prediction from Prediction Studio.

        Parameters
        ----------
        prediction_id : str, optional
            The unique ID of the prediction.
        label : str, optional
            The label of the prediction.

        Returns
        -------
        AsyncPrediction

        """
        uniques = kwargs if kwargs else {}
        if prediction_id:
            uniques["prediction_id"] = prediction_id
        if label:
            uniques["label"] = label
        pages = await self.list_predictions()
        return await pages.get(**uniques)  # type: ignore[union-attr, return-value]

    async def get_model(
        self,
        model_id: str | None = None,
        label: str | None = None,
        **kwargs,
    ) -> AsyncModel:
        """Finds and returns a specific model from Prediction Studio.

        Parameters
        ----------
        model_id : str, optional
            The unique ID of the model.
        label : str, optional
            The label of the model.

        Returns
        -------
        AsyncModel

        """
        uniques = kwargs if kwargs else {}
        if model_id:
            uniques["model_id"] = model_id.upper()
        if label:
            uniques["label"] = label
        pages = await self.list_models()
        return await pages.get(**uniques)  # type: ignore[union-attr, return-value]

    async def trigger_datamart_export(self) -> AsyncDatamartExport:
        """Initiates an export of model data to the Repository.

        Returns
        -------
        AsyncDatamartExport
            An object with information about the data export process.

        """
        from ....internal._exceptions import NoMonitoringExportError, PegaException

        endpoint = "/prweb/api/PredictionStudio/v1/datamart/export"
        try:
            response = await self._a_post(endpoint)
        except NoMonitoringExportError as e:
            raise e
        except PegaException as e:
            raise ValueError(
                "Error while triggering data mart export" + str(e),
            ) from e
        if response is None:
            response = {}
        return AsyncDatamartExport(client=self._client, **response)

    async def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: bool = False,
    ) -> AsyncPaginatedList[AsyncNotification] | pl.DataFrame:
        """Fetches a list of notifications from Prediction Studio.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None, optional
            The category of notifications to retrieve.
        return_df : bool, default False
            If True, returns as a DataFrame.

        Returns
        -------
        AsyncPaginatedList[AsyncNotification] or polars.DataFrame

        """
        endpoint = "prweb/api/PredictionStudio/v1/notifications"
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
