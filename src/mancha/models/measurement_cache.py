from mancha.models.measurement import Measurements


class MeasurementCache:
    """In-memory cache of measurements keyed by image stem and Mask ID."""

    def __init__(self) -> None:
        self._values: dict[tuple[str, int], Measurements] = {}

    def get(self, stem: str, mask_id: int) -> Measurements | None:
        return self._values.get((stem, int(mask_id)))

    def put(self, stem: str, mask_id: int, measurement: Measurements) -> None:
        self._values[(stem, int(mask_id))] = measurement

    def get_many(
        self, stem: str, mask_ids
    ) -> dict[int, Measurements]:
        result: dict[int, Measurements] = {}
        for mask_id in mask_ids:
            measurement = self.get(stem, mask_id)
            if measurement is not None:
                result[int(mask_id)] = measurement
        return result

    def put_many(self, stem: str, measurements: dict[int, Measurements]) -> None:
        for mask_id, measurement in measurements.items():
            self.put(stem, mask_id, measurement)

    def clear(self) -> None:
        self._values.clear()

    def __len__(self) -> int:
        return len(self._values)
