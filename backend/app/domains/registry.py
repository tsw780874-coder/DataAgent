from app.domains.base import DomainPlugin
from app.domains.enterprise import EnterpriseDomainPlugin
from app.domains.placeholders import FutureDomainPlugin


class DomainRegistry:
    def __init__(self) -> None:
        self._plugins: dict[str, DomainPlugin] = {}

    def register(self, plugin: DomainPlugin) -> None:
        if plugin.name in self._plugins:
            raise ValueError(f"Domain plugin already registered: {plugin.name}")
        self._plugins[plugin.name] = plugin

    def get(self, name: str) -> DomainPlugin:
        try:
            return self._plugins[name]
        except KeyError as exc:
            raise KeyError(f"Domain plugin not registered: {name}") from exc

    def list_names(self) -> list[str]:
        return sorted(self._plugins)

    def list_plugins(self) -> list[DomainPlugin]:
        return [self._plugins[name] for name in self.list_names()]


def create_default_domain_registry() -> DomainRegistry:
    registry = DomainRegistry()
    registry.register(EnterpriseDomainPlugin())
    registry.register(FutureDomainPlugin(name="finance", display_name="Finance"))
    registry.register(FutureDomainPlugin(name="game", display_name="Game"))
    registry.register(FutureDomainPlugin(name="entertainment", display_name="Entertainment"))
    registry.register(FutureDomainPlugin(name="medical", display_name="Medical"))
    return registry
