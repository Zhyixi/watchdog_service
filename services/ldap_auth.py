"""LDAP authentication service (FACA / CompanyMember pattern)."""

from __future__ import annotations

import re
from typing import Any

from services.auth_config import LDAP_AVAILABLE


class LDAPAuthenticationError(Exception):
    pass


class LDAPNotAvailableError(LDAPAuthenticationError):
    pass


class CompanyMember:
    LDAPServer = {
        "TPE": {
            "host": "ldap://10.110.15.1",
            "port": 389,
            "domain": "compal",
            "DC": "DC=compal,DC=com",
        },
        "KS": {
            "host": "ldap://10.129.128.100",
            "port": 389,
            "domain": "gi",
            "DC": "DC=gi,DC=compal,DC=com",
        },
        "VN": {
            "host": "ldap://10.144.2.100",
            "port": 389,
            "domain": "vn",
            "DC": "DC=vn,DC=compal,DC=com",
        },
        "CD": {
            "host": "ldap://10.129.128.100",
            "port": 389,
            "domain": "gi",
            "DC": "DC=gi,DC=compal,DC=com",
        },
    }

    def __init__(self, name: str, password: str, plant: str):
        if not LDAP_AVAILABLE:
            raise LDAPNotAvailableError("ldap3 is not installed")

        import ldap3
        from ldap3.core.exceptions import LDAPBindError

        try:
            server_info = CompanyMember.LDAPServer[plant]
        except KeyError as exc:
            raise LDAPAuthenticationError(f"Plant {plant} does not exist.") from exc

        server = ldap3.Server(host=server_info["host"], port=server_info["port"])
        user = f'{server_info["domain"]}\\{name}'

        try:
            self._connection = ldap3.Connection(
                server=server,
                user=user,
                password=password,
                auto_bind=True,
            )
        except LDAPBindError as exc:
            raise LDAPAuthenticationError(f"Member {name} authentication failed.") from exc

        self.plant = plant

    def get_id_and_department(self, name: str, plant: str) -> dict[str, str]:
        import ldap3

        try:
            dc = CompanyMember.LDAPServer[plant]["DC"]
        except KeyError as exc:
            raise LDAPAuthenticationError(f"Plant {plant} does not exist.") from exc

        self._connection.search(
            search_base=dc,
            search_filter=f"(sAMAccountName={name})",
            search_scope=ldap3.SUBTREE,
            attributes=["employeeID", "department"],
        )
        try:
            entry = self._connection.entries[0]
            employee_id = str(entry.employeeID)
            department = str(entry.department).split("\\")[-1]
            username = (
                re.search(r"CN=([^,]+)", str(entry)).group(1)
                if self._connection.entries
                else name
            )
            return {
                "employeeId": employee_id,
                "department": department,
                "username": username,
                "plant": plant,
            }
        except IndexError as exc:
            raise LDAPAuthenticationError(f"Member {name} does not exist.") from exc


def authenticate_ldap(username: str, password: str, plant: str) -> dict[str, Any]:
    member = CompanyMember(username, password, plant)
    return member.get_id_and_department(username, plant)
