"""Monitored locations. Public city coordinates across Malaysia."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Site:
    site_id: str
    name: str
    latitude: float
    longitude: float


SITES: tuple[Site, ...] = (
    Site("kul", "Kuala Lumpur", 3.1390, 101.6869),
    Site("pen", "George Town, Penang", 5.4141, 100.3288),
    Site("jhb", "Johor Bahru", 1.4927, 103.7414),
    Site("bki", "Kota Kinabalu", 5.9804, 116.0735),
    Site("kch", "Kuching", 1.5535, 110.3593),
)
