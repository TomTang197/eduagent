from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeploymentPlan:
    environment: str
    version: str

    def release_steps(self) -> list[str]:
        return [
            "dry-run migrations",
            "build application images",
            "deploy backend workers first",
            "deploy api service",
            "deploy frontend service",
            "run smoke tests",
            f"mark {self.environment} release {self.version} healthy",
        ]

    def rollback_steps(self) -> list[str]:
        return [
            "pause traffic shift",
            "rollback application image",
            "restore previous prompt versions",
            "run rollback smoke tests",
        ]
