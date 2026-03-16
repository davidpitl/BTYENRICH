from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional, Dict, Any
import json
import yaml
from src.BTYENRICH.utils.gcp_metadata import GCPMetadata


class ConfigError(Exception):
    """Base exception for configuration errors."""

    pass


class ConfigLoaderError(ConfigError):
    """Exception raised when there's an error loading configuration."""

    pass


class ConfigFormatError(ConfigError):
    """Exception raised when there's an error with the configuration format."""

    pass


class ConfigStrategy(Enum):
    """Strategy for loading configuration."""

    AUTO = "auto"
    SOLO_ARCHIVO = "solo_archivo"
    SOLO_GCP = "solo_gcp"


class ConfigLoader(ABC):
    """Abstract base class for configuration loaders."""

    @abstractmethod
    def load(self) -> Dict[str, Any]:
        """Load configuration and return it as a dictionary.

        Returns:
            Dict[str, Any]: Configuration dictionary

        Raises:
            ConfigLoaderError: If there's an error loading the configuration
        """
        raise NotImplementedError("Subclasses must implement this method")


class FileConfigLoader(ConfigLoader):
    """Base class for file-based configuration loaders."""

    def __init__(self, path: Optional[str] = None, content: Optional[str] = None):
        """Initialize the loader.

        Args:
            path: Path to the configuration file
            content: Configuration content as string
        """
        if not path and not content:
            raise ConfigLoaderError("Either path or content must be provided")
        self._path = path
        self._content = content

    def load(self) -> Dict[str, Any]:
        """Load configuration from file or content.

        Returns:
            Dict[str, Any]: Configuration dictionary

        Raises:
            ConfigLoaderError: If there's an error loading the configuration
        """
        try:
            if self._path:
                return self._load_from_file()
            return self._load_from_content()
        except Exception as e:
            raise ConfigLoaderError(f"Error loading configuration: {e}")

    def _load_from_file(self) -> Dict[str, Any]:
        """Load configuration from file."""
        with open(self._path, "r") as file:
            return self._load_from_content(file.read())

    @abstractmethod
    def _load_from_content(self, content: Optional[str] = None) -> Dict[str, Any]:
        """Load configuration from content string."""
        raise NotImplementedError("Subclasses must implement this method")


class YamlConfigLoader(FileConfigLoader):
    """YAML configuration loader."""

    def _load_from_content(self, content: Optional[str] = None) -> Dict[str, Any]:
        try:
            return yaml.safe_load(content or self._content)
        except yaml.YAMLError as e:
            raise ConfigFormatError(f"Invalid YAML format: {e}")


class JsonConfigLoader(FileConfigLoader):
    """JSON configuration loader."""

    def _load_from_content(self, content: Optional[str] = None) -> Dict[str, Any]:
        try:
            return json.loads(content or self._content or "")
        except json.JSONDecodeError as e:
            raise ConfigFormatError(f"Invalid JSON format: {e}")


class GCPConfigLoader(ConfigLoader):
    """GCP Parameter Manager configuration loader."""

    def __init__(self, name: str, project: Optional[str] = None):
        if not name:
            raise ConfigLoaderError("El nombre de la configuración es requerido")
        self._name = name
        self._project = project
        self._metadata = GCPMetadata()

    def load(self) -> Dict[str, Any]:
        try:
            import google.auth
            from google.cloud import parametermanager_v1
            from google.cloud.parametermanager_v1 import ParameterFormat
            from google.cloud.parametermanager_v1.types.service import Parameter
        except Exception as exc:
            raise ConfigLoaderError(f"Missing GCP libraries: {exc}")
        try:
            credentials, project_id = google.auth.default()
            self._complete_projectid(credentials, project_id)
            return self._get_config_parameters(
                parametermanager_v1, ParameterFormat, Parameter
            )
        except Exception as e:
            raise ConfigLoaderError(f"Error loading GCP configuration: {e}")

    def _complete_projectid(
        self, credentials, project_from_default_auth: Optional[str]
    ) -> None:
        self._project = (
            self._project
            or project_from_default_auth
            or (
                self._metadata.get_project_id()
                if self._metadata.is_reachable()
                else None
            )
            or credentials.quota_project_id
        )

    def _get_config_parameters(self, pm, ParameterFormat, Parameter) -> Dict[str, Any]:
        try:
            client = pm.ParameterManagerClient()
            from google.cloud.parametermanager_v1 import GetParameterRequest

            request = GetParameterRequest(
                name=f"projects/{self._project}/locations/global/parameters/{self._name}"
            )
            parameter = client.get_parameter(request=request)
            last_version = (
                client.list_parameter_versions(
                    request=pm.ListParameterVersionsRequest(
                        parent=f"projects/{self._project}/locations/global/parameters/{self._name}",
                        order_by="create_time desc",
                    )
                )
                .parameter_versions[0]
                .name
            )
            response = client.render_parameter_version(
                request=pm.RenderParameterVersionRequest(name=last_version)
            )
            return self._format_configuration(
                response.rendered_payload, parameter, ParameterFormat
            )
        except Exception as e:
            raise ConfigLoaderError(f"Error getting parameters from GCP: {e}")

    def _format_configuration(
        self, configuration: str, parameter, ParameterFormat
    ) -> Dict[str, Any]:
        try:
            if parameter.format == ParameterFormat.YAML:
                return YamlConfigLoader(content=configuration).load()
            if parameter.format == ParameterFormat.JSON:
                return JsonConfigLoader(content=configuration).load()
            raise ConfigFormatError(
                f"Unsupported configuration format: {parameter.format}"
            )
        except Exception as e:
            raise ConfigFormatError(f"Error formatting configuration: {e}")


class ConfigFactory:
    """Factory for creating configuration loaders."""

    DEFAULT_CONFIG_PATH = "config/config.local.yaml"

    @classmethod
    def create(
        cls,
        name: str,
        project: Optional[str] = None,
        strategy: ConfigStrategy = ConfigStrategy.AUTO,
    ) -> Dict[str, Any]:
        try:
            if strategy == ConfigStrategy.AUTO:
                return cls._load_auto(name, project)
            if strategy == ConfigStrategy.SOLO_ARCHIVO:
                return cls._load_file()
            if strategy == ConfigStrategy.SOLO_GCP:
                return cls._load_gcp(name, project)
            raise ConfigLoaderError("Estrategia de configuración no soportada")
        except Exception as e:
            raise ConfigLoaderError(f"Error creating configuration: {e}")

    @classmethod
    def _load_auto(cls, name: str, project: Optional[str] = None) -> Dict[str, Any]:
        try:
            return cls._load_gcp(name, project)
        except ConfigLoaderError as e:
            print(f"Error loading GCP configuration: {e}")
            try:
                return cls._load_file()
            except ConfigLoaderError as e2:
                print(f"Error loading file configuration: {e2}")
                raise ConfigLoaderError(
                    f"Failed to load configuration from both GCP ({e}) and file ({e2})"
                )

    @classmethod
    def _load_file(cls) -> Dict[str, Any]:
        raw = YamlConfigLoader(path=cls.DEFAULT_CONFIG_PATH).load()
        return raw

    @classmethod
    def _load_gcp(cls, name: str, project: Optional[str] = None) -> Dict[str, Any]:
        raw = GCPConfigLoader(name=name, project=project).load()
        return raw


config = ConfigFactory.create(name="iapip")

if __name__ == "__main__":
    print(config)
