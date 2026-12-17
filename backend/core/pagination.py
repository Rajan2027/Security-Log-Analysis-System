from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardPagination(PageNumberPagination):
    """page / page_size (max 100) with the response shape from the API specification."""

    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "page_size": self.get_page_size(self.request),
                "results": data,
            }
        )


class EventPagination(StandardPagination):
    """Event searches only reach the first MAX_RESULT_WINDOW results.

    Skipping a million rows to show the last page took about 5 s in a measurement on one million
    events; nobody reads that deep, so analysts are asked to narrow the search instead.
    """

    MAX_RESULT_WINDOW = 10_000

    def paginate_queryset(self, queryset, request, view=None):
        size = self.get_page_size(request) or self.page_size
        try:
            number = int(request.query_params.get(self.page_query_param, 1))
        except (TypeError, ValueError):
            number = 1
        if number * size > self.MAX_RESULT_WINDOW:
            from .exceptions import ApiProblem

            raise ApiProblem(
                400,
                "result_window_too_large",
                f"Only the first {self.MAX_RESULT_WINDOW:,} results can be paged through. "
                "Narrow the time range or add filters.",
            )
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        response = super().get_paginated_response(data)
        response.data["window_limit"] = self.MAX_RESULT_WINDOW
        return response
