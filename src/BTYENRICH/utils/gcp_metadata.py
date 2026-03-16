import requests


class GCPMetadata:
    # https://cloud.google.com/compute/docs/metadata/overview

    _BASE_URL = "http://metadata.google.internal/computeMetadata/v1"

    def __init__(self):
        pass

    def is_reachable(self) -> bool:
        """
        This method should be called before to check if the metadata server is reachable.
        """
        try:
            self.get("")
            return True
        except Exception:
            return False

    def get(self, path: str, timeout: int = 5) -> str:
        url = f"{self._BASE_URL}/{path.lstrip('/')}"
        headers = {"Metadata-Flavor": "Google"}

        response = requests.get(url=url, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.text

    def get_project_id(self) -> str:
        return self.get("project/project-id")

    def get_full_zone(self) -> str:
        return self.get("instance/zone")

    def get_zone(self) -> str:
        zone = self.get_full_zone()
        return zone.split("/")[-1]

    def get_region(self) -> str:
        zone = self.get_zone()
        return "-".join(zone.split("-")[:-1])
