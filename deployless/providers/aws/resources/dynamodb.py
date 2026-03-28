"""
DynamoDB table resource definition for deployless.

Always produces ``AWS::DynamoDB::Table`` regardless of key schema,
avoiding the CloudFormation replacement risk of ``AWS::Serverless::SimpleTable``.
"""
from __future__ import annotations

import re

from deployless.providers.aws.resources.base import Resource

VALID_KEY_TYPES = {"S", "N", "B"}
VALID_PROJECTIONS = {"ALL", "KEYS_ONLY", "INCLUDE"}
VALID_STREAM_TYPES = {"NEW_IMAGE", "OLD_IMAGE", "NEW_AND_OLD_IMAGES", "KEYS_ONLY"}
VALID_BILLING_MODES = {"PAY_PER_REQUEST", "PROVISIONED"}


def _to_pascal(name: str) -> str:
    """Convert a hyphen/underscore-separated name to PascalCase."""
    return "".join(w.capitalize() for w in re.split(r"[-_]", name))


class DynamoDB(Resource):
    """
    DynamoDB table resource. Always generates ``AWS::DynamoDB::Table``.

    - billing_mode defecto  → PAY_PER_REQUEST
    - SSE habilitado por defecto
    """

    def __init__(
        self,
        table_name: str,
        pk: str = "id",
        pk_type: str = "S",
        sk: str | None = None,
        sk_type: str = "S",
        gsi: list | None = None,
        billing_mode: str = "PAY_PER_REQUEST",
        read_capacity: int | None = None,
        write_capacity: int | None = None,
        ttl_attribute: str | None = None,
        stream: str | None = None,
        point_in_time_recovery: bool = False,
        sse_enabled: bool = True,
        deletion_policy: str = "Delete",
        existing: bool = False,
    ):
        """
        Args:
            table_name: Physical DynamoDB table name.
            pk: Partition key attribute name (default ``"id"``).
            pk_type: Partition key type — ``"S"`` (String), ``"N"`` (Number), or ``"B"`` (Binary).
            sk: Sort key attribute name; omit for partition-key-only tables.
            sk_type: Sort key type; same allowed values as *pk_type*.
            gsi: List of GSI definition dicts.  Each dict must have ``name``, ``pk``, and
                 optional ``pk_type``, ``sk``, ``sk_type``, ``projection``, ``non_key_attributes``.
            billing_mode: ``"PAY_PER_REQUEST"`` (default) or ``"PROVISIONED"``.
            read_capacity: Provisioned read capacity units (required when billing_mode is PROVISIONED).
            write_capacity: Provisioned write capacity units (required when billing_mode is PROVISIONED).
            ttl_attribute: Attribute name to use for TTL expiry.
            stream: DynamoDB Streams view type (e.g. ``"NEW_AND_OLD_IMAGES"``), or ``None`` to disable.
            point_in_time_recovery: Enable Point-In-Time Recovery (PITR).
            sse_enabled: Enable server-side encryption (KMS-managed); only applies to full tables.
            deletion_policy: CloudFormation deletion policy — ``"Delete"`` (default), ``"Retain"``, etc.
            existing: If ``True``, the table already exists in AWS and no resource is created;
                      the table name is used directly as the env var value.
        """
        self.table_name = table_name
        self.pk = pk
        self.pk_type = pk_type
        self.sk = sk
        self.sk_type = sk_type
        self.gsi = gsi or []
        self.billing_mode = billing_mode
        self.read_capacity = read_capacity
        self.write_capacity = write_capacity
        self.ttl_attribute = ttl_attribute
        self.stream = stream
        self.point_in_time_recovery = point_in_time_recovery
        self.sse_enabled = sse_enabled
        self.deletion_policy = deletion_policy
        self.existing = existing

    def _resource_name(self) -> str:
        """Return the physical DynamoDB table name."""
        return self.table_name

    def _logical_id(self) -> str:
        """
        Return the CloudFormation logical ID for this table.

        Strips trailing ``-table`` / ``_table`` suffixes from the table name
        before converting to PascalCase and appending ``"Table"``.
        """
        name = self.table_name
        for suffix in ["-table", "_table"]:
            if name.lower().endswith(suffix):
                name = name[: -len(suffix)]
        return _to_pascal(name) + "Table"

    def env_var_name(self) -> str:
        """
        Return the Lambda environment variable name for this table.

        Example: ``"users-table"`` → ``"USERS_TABLE"``.
        """
        name = self.table_name
        for suffix in ["-table", "_table"]:
            if name.lower().endswith(suffix):
                name = name[: -len(suffix)]
        return re.sub(r"[-]", "_", name).upper() + "_TABLE"

    def env_var_value(self):
        """Return the table name directly if existing, otherwise a CloudFormation ``Ref``."""
        if self.existing:
            return self.table_name
        return {"Ref": self._logical_id()}

    def to_cfn(self) -> dict:
        """Return the CloudFormation resource dict, or an empty dict when ``existing=True``."""
        if self.existing:
            return {}
        return self._full_table()

    VALID_PERMISSION_LEVELS = {"crud", "read", "write"}

    def to_policy(self, level: str = "crud") -> list[dict]:
        """Return SAM policy templates for the given permission level."""
        policy_map = {
            "crud": "DynamoDBCrudPolicy",
            "read": "DynamoDBReadPolicy",
            "write": "DynamoDBWritePolicy",
        }
        ref = self.table_name if self.existing else {"Ref": self._logical_id()}
        return [{policy_map[level]: {"TableName": ref}}]

    def validate(self) -> list[str]:
        """Return a list of validation error strings; empty list means valid."""
        errors = []
        if not self.table_name:
            errors.append("DynamoDB: table_name no puede estar vacío")
        if self.pk_type not in VALID_KEY_TYPES:
            errors.append(f"DynamoDB '{self.table_name}': pk_type='{self.pk_type}' inválido. Usar: {VALID_KEY_TYPES}")
        if self.sk and self.sk_type not in VALID_KEY_TYPES:
            errors.append(f"DynamoDB '{self.table_name}': sk_type='{self.sk_type}' inválido. Usar: {VALID_KEY_TYPES}")
        if self.billing_mode not in VALID_BILLING_MODES:
            errors.append(
                f"DynamoDB '{self.table_name}': billing_mode='{self.billing_mode}'"
                f" inválido. Usar: {VALID_BILLING_MODES}"
            )
        if self.stream and self.stream not in VALID_STREAM_TYPES:
            errors.append(
                f"DynamoDB '{self.table_name}': stream='{self.stream}'"
                f" inválido. Usar: {VALID_STREAM_TYPES}"
            )
        for i, index in enumerate(self.gsi):
            label = index.get("name", f"GSI[{i}]")
            if not index.get("name"):
                errors.append(f"DynamoDB '{self.table_name}': GSI[{i}] falta 'name'")
            if not index.get("pk"):
                errors.append(f"DynamoDB '{self.table_name}': GSI '{label}' falta 'pk'")
            if index.get("pk_type", "S") not in VALID_KEY_TYPES:
                errors.append(f"DynamoDB '{self.table_name}': GSI '{label}' pk_type inválido")
            if index.get("sk") and index.get("sk_type", "S") not in VALID_KEY_TYPES:
                errors.append(f"DynamoDB '{self.table_name}': GSI '{label}' sk_type inválido")
            projection = index.get("projection", "ALL")
            if projection not in VALID_PROJECTIONS:
                errors.append(
                    f"DynamoDB '{self.table_name}': GSI '{label}'"
                    f" projection='{projection}' inválido. Usar: {VALID_PROJECTIONS}"
                )
            if projection == "INCLUDE" and not index.get("non_key_attributes"):
                errors.append(
                    f"DynamoDB '{self.table_name}': GSI '{label}'"
                    " projection='INCLUDE' requiere 'non_key_attributes'"
                )
        return errors

    def _full_table(self) -> dict:
        """Build an ``AWS::DynamoDB::Table`` resource (with sort key and/or GSIs)."""
        attr_defs: dict[str, str] = {self.pk: self.pk_type}
        key_schema = [{"AttributeName": self.pk, "KeyType": "HASH"}]

        if self.sk:
            attr_defs[self.sk] = self.sk_type
            key_schema.append({"AttributeName": self.sk, "KeyType": "RANGE"})

        gsi_list = []
        for gsi in self.gsi:
            gsi_pk = gsi["pk"]
            gsi_pk_type = gsi.get("pk_type", "S")
            gsi_sk = gsi.get("sk")
            gsi_sk_type = gsi.get("sk_type", "S")
            attr_defs[gsi_pk] = gsi_pk_type
            if gsi_sk:
                attr_defs[gsi_sk] = gsi_sk_type

            gsi_ks = [{"AttributeName": gsi_pk, "KeyType": "HASH"}]
            if gsi_sk:
                gsi_ks.append({"AttributeName": gsi_sk, "KeyType": "RANGE"})

            projection_type = gsi.get("projection", "ALL")
            projection = {"ProjectionType": projection_type}
            if projection_type == "INCLUDE":
                projection["NonKeyAttributes"] = gsi.get("non_key_attributes", [])

            gsi_list.append({
                "IndexName": gsi["name"],
                "KeySchema": gsi_ks,
                "Projection": projection,
            })

        props = {
            "TableName": self.table_name,
            "BillingMode": self.billing_mode,
            "AttributeDefinitions": [
                {"AttributeName": k, "AttributeType": v}
                for k, v in attr_defs.items()
            ],
            "KeySchema": key_schema,
            "SSESpecification": {"SSEEnabled": self.sse_enabled},
        }

        if self.billing_mode == "PROVISIONED":
            props["ProvisionedThroughput"] = {
                "ReadCapacityUnits": self.read_capacity or 5,
                "WriteCapacityUnits": self.write_capacity or 5,
            }
        if gsi_list:
            props["GlobalSecondaryIndexes"] = gsi_list
        if self.ttl_attribute:
            props["TimeToLiveSpecification"] = {
                "AttributeName": self.ttl_attribute,
                "Enabled": True,
            }
        if self.stream:
            props["StreamSpecification"] = {"StreamViewType": self.stream}
        if self.point_in_time_recovery:
            props["PointInTimeRecoverySpecification"] = {"PointInTimeRecoveryEnabled": True}

        resource = {"Type": "AWS::DynamoDB::Table", "Properties": props}
        if self.deletion_policy != "Delete":
            resource["DeletionPolicy"] = self.deletion_policy
        return resource
