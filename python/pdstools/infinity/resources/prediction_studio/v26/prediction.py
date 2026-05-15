from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal, overload
from collections.abc import Callable

import polars as pl

from ....internal._exceptions import PegaException, PegaMLopsError
from ....internal._pagination import AsyncPaginatedList, PaginatedList
from ....internal._resource import api_method
from ..base import AsyncNotification, Notification
from ..types import NotificationCategory
from ..v24_2.prediction import AsyncPrediction as AsyncPredictionPrevious
from ..v24_2.prediction import Prediction as PredictionPrevious

import logging

logger = logging.getLogger(__name__)


class _PredictionV26Mixin:
    """v26 Prediction business logic — shared parts."""

    # Declared for mypy — provided by concrete base classes at runtime
    if TYPE_CHECKING:
        prediction_id: str
        _a_get: Callable[..., Any]
        _a_post: Callable[..., Any]

    @api_method
    async def describe(self):
        """Describe the attributes of the prediction using V4 API.

        Returns
        -------
        dict
            A dictionary containing full prediction details including
            contexts, models, and supporting models.

        """
        endpoint = f"/prweb/api/PredictionStudio/v4/predictions/{self.prediction_id}"
        return await self._a_get(endpoint)

    async def _get_models(self) -> list[dict[str, str]]:
        """Internal function to fetch models linked to a specific prediction.

        Uses the V4 describe prediction endpoint to gather all models
        that are connected to a particular prediction. It organizes
        these models into three groups: default models, category models,
        and supporting models.

        Returns
        -------
        list of dict
            A collection of model dicts associated with the prediction.

        """
        models_list = []
        endpoint = f"/prweb/api/PredictionStudio/v4/predictions/{self.prediction_id}"
        prediction_details = await self._a_get(endpoint)
        # Extract default models from context and create PredictionModel instances
        for context in prediction_details.get("context", []):
            for model_detail in context.get("defaultModels", []):
                model = dict(**model_detail)
                model["model_type"] = "Primary Model"
                model["contextName"] = context.get("contextName")
                model["prediction_id"] = self.prediction_id
                models_list.append(model)
            for model_detail in context.get("categoryModels", []):
                model = dict(**model_detail)
                model["model_type"] = "CategoryModel"
                model["contextName"] = context.get("contextName")
                model["prediction_id"] = self.prediction_id
                models_list.append(model)
        for model_detail in prediction_details.get("supportingModels", []):
            model = dict(**model_detail)
            model["model_type"] = "Supporting model"
            model["prediction_id"] = self.prediction_id
            models_list.append(model)
        return models_list

    @api_method
    async def execute_prediction(
        self,
        predictors: list[dict[str, str]] | None = None,
        subject_ids: list[dict[str, str]] | None = None,
        settings: dict[str, Any] | None = None,
        time_to_live: str | None = None,
    ) -> dict:
        """Executes a prediction and returns the results.

        Calls ``POST /v2/prediction/{predictionID}/execute`` to run
        the prediction with the given predictors, subjects, and settings.

        Parameters
        ----------
        predictors : list of dict, optional
            A list of predictor dictionaries, each containing the predictor
            name and value to use for the execution.
        subject_ids : list of dict, optional
            A list of subject identifier dictionaries.
        settings : dict, optional
            Execution settings such as output format or model overrides.
        time_to_live : str, optional
            Time to live in the pxDecisionResults dataset for this
            execution result.

        Returns
        -------
        dict
            The execution response including prediction results and
            evidence information.

        Raises
        ------
        PegaMLopsError
            If there is an error executing the prediction.

        """
        endpoint = f"/prweb/api/PredictionStudio/v2/prediction/{self.prediction_id}/execute"
        data: dict[str, Any] = {}
        if predictors is not None:
            data["predictors"] = predictors
        if subject_ids is not None:
            data["subjectId"] = subject_ids
        if settings is not None:
            data["settings"] = settings
        if time_to_live is not None:
            data["timeToLive"] = time_to_live
        try:
            return await self._a_post(endpoint, data=data)
        except PegaException as e:
            raise PegaMLopsError(
                f"Error executing prediction {self.prediction_id}: {e}",
            ) from e

    @api_method
    async def get_notifications_v2(
        self,
        category: str | None = None,
        application: str | None = None,
        page_size: int = -1,
    ) -> list[dict]:
        """Fetches prediction notifications using the V2 API.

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
        endpoint = f"/prweb/api/PredictionStudio/v2/predictions/{self.prediction_id}/notifications"
        params: dict[str, Any] = {}
        if category is not None:
            params["category"] = category
        if application is not None:
            params["application"] = application
        if page_size != -1:
            params["pageSize"] = page_size
        response = await self._a_get(endpoint, **params)
        return response.get("notifications", [])


# -- Concrete sync class -----------------------------------------------------


class Prediction(_PredictionV26Mixin, PredictionPrevious):
    """The ``Prediction`` class provides functionality including retrieving
    notifications, models, adding conditional models, getting champion
    challengers, metrics, and plotting metrics.
    """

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
        """Fetches a list of notifications for a specific prediction.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None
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
        endpoint = f"prweb/api/PredictionStudio/v1/predictions/{self.prediction_id}/notifications"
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

    def get_champion_challengers(self):
        """Fetches list of ChampionChallenger objects linked to the prediction.

        Returns
        -------
        list of ChampionChallenger
            A list of entries, each pairing a primary model with its
            challenger across various segments of the prediction.

        """
        from .champion_challenger import ChampionChallenger
        from .model import Model

        ccs = []
        from ....internal._resource import _run_sync

        models = _run_sync(self._get_models)
        non_active = [mod for mod in models if mod["role"] not in {"ACTIVE", "CHAMPION"}]

        only_active = [
            mod for mod in models if all(key not in mod for key in ["championPercentage", "challengerPercentage"])
        ]

        for model in non_active:
            active_model_temp = {
                "modelId": model["id"],
                "label": model["label"],
                "modelType": model["type"],
                "status": model["role"],
                "componentName": model["componentName"],
                "modelingTechnique": model["modelingTechnique"],
            }
            ccs.append(
                ChampionChallenger(
                    client=self._client,
                    prediction_id=self.prediction_id,
                    champion_percentage=100 - model["challengerPercentage"],
                    challenger_model=Model(client=self._client, **active_model_temp),
                    context=model["contextName"],
                    category=model["categoryName"] if model.get("categoryName") is not None else None,
                    model_objective=model["model_type"],
                    active_model=[
                        Model(
                            client=self._client,
                            modelId=mod["id"],
                            label=mod["label"],
                            modelType=mod["type"],
                            status=mod["role"],
                            componentName=mod["componentName"],
                            modelingTechnique=mod["modelingTechnique"]
                            if mod.get("modelingTechnique") is not None
                            else None,
                        )
                        for mod in models
                        if model["activeModel"] is not None
                        and mod["id"] == model["activeModel"]
                        and mod["contextName"] == model["contextName"]
                    ][0],
                ),
            )

        for model in only_active:
            active_model_temp = {
                "modelId": model["id"],
                "label": model["label"],
                "modelType": model["type"],
                "status": model["role"],
                "componentName": model["componentName"],
                "modelingTechnique": model["modelingTechnique"] if model.get("modelingTechnique") is not None else None,
            }
            ccs.append(
                ChampionChallenger(
                    client=self._client,
                    prediction_id=self.prediction_id,
                    context=model["contextName"],
                    model_objective=model["model_type"],
                    category=model["categoryName"] if model.get("categoryName") is not None else None,
                    challenger_model=None,
                    active_model=Model(client=self._client, **active_model_temp),
                ),
            )

        return ccs

    def add_conditional_model(
        self,
        new_model,
        category: str,
        context: str | None = None,
    ):
        """Incorporates a new model into a prediction for a specified category
        and context.

        Parameters
        ----------
        new_model : str or Model
            Identifier of the model to be added.
        category : str
            The category under which the model will be classified.
        context : str, optional
            The specific context or scenario in which the model will be
            utilized.

        Returns
        -------
        ChampionChallenger
            An object detailing the updated configuration with the newly
            added model.

        """
        from .model import Model

        if isinstance(new_model, Model):
            new_model = new_model.model_id
        if context is None:
            context = "NoContext"
        endpoint = (
            f"prweb/api/PredictionStudio/v4/predictions/{self.prediction_id}/category/{category}/models/{new_model}"
        )
        data = {}
        if context:
            data["contextName"] = context
        try:
            response = self._post(endpoint, data=data)
        except PegaException as e:
            raise PegaMLopsError(
                "Error when adding Conditional model: " + str(e),
            ) from e
        if not response:
            raise PegaMLopsError("Add conditional model failed")
        champion_challengers = self.get_champion_challengers()
        for cc in champion_challengers:
            if cc.category is not None:
                if (
                    cc.active_model.model_id.lower() == new_model.lower()
                    and cc.context.lower() == context.lower()
                    and cc.category.lower() == category.lower()
                ):
                    return cc


# -- Concrete async class ----------------------------------------------------


class AsyncPrediction(_PredictionV26Mixin, AsyncPredictionPrevious):
    """Async variant of the v26 Prediction."""

    async def get_notifications(
        self,
        category: NotificationCategory | None = None,
        return_df: bool = False,
    ) -> AsyncPaginatedList[AsyncNotification] | pl.DataFrame:
        """Fetches a list of notifications for a specific prediction.

        Parameters
        ----------
        category : {"All", "Responses", "Performance", "Model approval", "Output", "Predictors", "Prediction deployment", "Generic"} or None
            The category of notifications to retrieve.
        return_df : bool, default False
            If True, returns the notifications as a DataFrame.

        Returns
        -------
        AsyncPaginatedList[AsyncNotification] or polars.DataFrame
            A list of notifications or a DataFrame.

        """
        endpoint = f"prweb/api/PredictionStudio/v1/predictions/{self.prediction_id}/notifications"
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

    async def get_champion_challengers(self):
        """Fetches list of ChampionChallenger objects linked to the prediction.

        Returns
        -------
        list of AsyncChampionChallenger
            Champion-challenger pairs from a prediction.

        """
        from .champion_challenger import AsyncChampionChallenger
        from .model import AsyncModel

        ccs = []
        models = await self._get_models()
        non_active = [mod for mod in models if mod["role"] not in {"ACTIVE", "CHAMPION"}]

        only_active = [
            mod for mod in models if all(key not in mod for key in ["championPercentage", "challengerPercentage"])
        ]

        for model in non_active:
            active_model_temp = {
                "modelId": model["id"],
                "label": model["label"],
                "modelType": model["type"],
                "status": model["role"],
                "componentName": model["componentName"],
                "modelingTechnique": model["modelingTechnique"],
            }
            ccs.append(
                AsyncChampionChallenger(
                    client=self._client,
                    prediction_id=self.prediction_id,
                    champion_percentage=100 - model["challengerPercentage"],
                    challenger_model=AsyncModel(
                        client=self._client,
                        **active_model_temp,
                    ),
                    context=model["contextName"],
                    category=model["categoryName"] if model.get("categoryName") is not None else None,
                    model_objective=model["model_type"],
                    active_model=[
                        AsyncModel(
                            client=self._client,
                            modelId=mod["id"],
                            label=mod["label"],
                            modelType=mod["type"],
                            status=mod["role"],
                            componentName=mod["componentName"],
                            modelingTechnique=mod["modelingTechnique"]
                            if mod.get("modelingTechnique") is not None
                            else None,
                        )
                        for mod in models
                        if model["activeModel"] is not None
                        and mod["id"] == model["activeModel"]
                        and mod["contextName"] == model["contextName"]
                    ][0],
                ),
            )

        for model in only_active:
            active_model_temp = {
                "modelId": model["id"],
                "label": model["label"],
                "modelType": model["type"],
                "status": model["role"],
                "componentName": model["componentName"],
                "modelingTechnique": model["modelingTechnique"] if model.get("modelingTechnique") is not None else None,
            }
            ccs.append(
                AsyncChampionChallenger(
                    client=self._client,
                    prediction_id=self.prediction_id,
                    context=model["contextName"],
                    model_objective=model["model_type"],
                    category=model["categoryName"] if model.get("categoryName") is not None else None,
                    challenger_model=None,
                    active_model=AsyncModel(client=self._client, **active_model_temp),
                ),
            )

        return ccs

    async def add_conditional_model(
        self,
        new_model,
        category: str,
        context: str | None = None,
    ):
        """Incorporates a new model into a prediction for a specified category
        and context.

        Parameters
        ----------
        new_model : str or AsyncModel
            Identifier of the model to be added.
        category : str
            The category under which the model will be classified.
        context : str, optional
            The specific context or scenario.

        Returns
        -------
        AsyncChampionChallenger
            An object detailing the updated configuration.

        """
        from .model import AsyncModel

        if isinstance(new_model, AsyncModel):
            new_model = new_model.model_id
        if context is None:
            context = "NoContext"
        endpoint = (
            f"prweb/api/PredictionStudio/v4/predictions/{self.prediction_id}/category/{category}/models/{new_model}"
        )
        data = {}
        if context:
            data["contextName"] = context
        try:
            response = await self._a_post(endpoint, data=data)
        except PegaException as e:
            raise PegaMLopsError(
                "Error when adding Conditional model: " + str(e),
            ) from e
        if not response:
            raise PegaMLopsError("Add conditional model failed")
        champion_challengers = await self.get_champion_challengers()
        for cc in champion_challengers:
            if cc.category is not None:
                if (
                    cc.active_model.model_id.lower() == new_model.lower()
                    and cc.context.lower() == context.lower()
                    and cc.category.lower() == category.lower()
                ):
                    return cc
