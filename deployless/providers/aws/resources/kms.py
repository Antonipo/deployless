"""
KMS key resource definition for deployless.

Produces an ``AWS::KMS::Key`` resource (and optionally an ``AWS::KMS::Alias``)
with sensible defaults: symmetric encryption, automatic key rotation, and a
root-account key policy.
"""
from __future__ import annotations

import re

from deployless.providers.aws.resources.base import Resource

VALID_KEY_USAGES = {"ENCRYPT_DECRYPT", "SIGN_VERIFY", "GENERATE_VERIFY_MAC"}
VALID_KEY_SPECS = {
    "SYMMETRIC_DEFAULT",
    "RSA_2048", "RSA_3072", "RSA_4096",
    "ECC_NIST_P256", "ECC_NIST_P384", "ECC_NIST_P521", "ECC_SECG_P256K1",
    "HMAC_224", "HMAC_256", "HMAC_384", "HMAC_512",
}


def _to_pascal(name: str) -> str:
    """Convert a hyphen/underscore/slash-separated name to PascalCase."""
    return "".join(w.capitalize() for w in re.split(r"[-_/]", name))


class KMS(Resource):
    """KMS Key resource. Symmetric with auto-rotation by default."""

    def __init__(
        self,
        alias: str | None = None,
        description: str | None = None,
        key_usage: str = "ENCRYPT_DECRYPT",
        key_spec: str = "SYMMETRIC_DEFAULT",
        enable_rotation: bool | None = None,   # None → auto: True for SYMMETRIC_DEFAULT, False otherwise
        deletion_policy: str = "Retain",
        existing_key_id: str | None = None,
        env_var: str | None = None,
    ):
        """
        Args:
            alias: KMS key alias (with or without the ``alias/`` prefix).
                   Also used to derive the logical ID and environment variable name.
            description: Human-readable description stored on the KMS key.
            key_usage: Key usage — ``"ENCRYPT_DECRYPT"`` (default), ``"SIGN_VERIFY"``,
                       or ``"GENERATE_VERIFY_MAC"``.
            key_spec: Key material type — ``"SYMMETRIC_DEFAULT"`` (default), ``"RSA_2048"``,
                      ``"ECC_NIST_P256"``, ``"HMAC_256"``, etc.
            enable_rotation: Enable annual automatic key rotation.  Defaults to ``True``
                             for symmetric keys and ``False`` for all others.
            deletion_policy: CloudFormation deletion policy — ``"Retain"`` (default), ``"Delete"``, etc.
            existing_key_id: ARN or key ID of an existing KMS key.  When set, no resource is
                             created and this value is used as the env var value.
            env_var: Override the auto-derived environment variable name.
        """
        self.alias = alias
        self.description = description
        self.env_var = env_var
        self.key_usage = key_usage
        self.key_spec = key_spec
        # Auto-rotation only valid for symmetric keys
        if enable_rotation is None:
            self.enable_rotation = (key_spec == "SYMMETRIC_DEFAULT")
        else:
            self.enable_rotation = enable_rotation
        self.deletion_policy = deletion_policy
        self.existing_key_id = existing_key_id

    def _resource_name(self) -> str:
        """Return the resource name derived from the alias, or ``"kms-key"`` when no alias is set."""
        alias = self.alias or "kms-key"
        return alias.replace("alias/", "")

    def _logical_id(self) -> str:
        """Return the CloudFormation logical ID derived from the key alias, or ``"AppKey"`` when none is set."""
        if self.alias:
            name = self.alias.replace("alias/", "")
            return _to_pascal(name) + "Key"
        return "AppKey"

    def arn_ref(self):
        """Returns the appropriate ARN reference for use in IAM policies."""
        if self.existing_key_id:
            if self.existing_key_id.startswith("arn:"):
                return self.existing_key_id
            return {
                "Fn::Sub": f"arn:aws:kms:${{AWS::Region}}:${{AWS::AccountId}}:key/{self.existing_key_id}"
            }
        return {"Fn::GetAtt": [self._logical_id(), "Arn"]}

    def env_var_name(self) -> str:
        """
        Return the Lambda environment variable name for this key ID.

        Uses *env_var* when provided, otherwise derives from the alias
        (e.g. ``"alias/my-key"`` → ``"MY_KEY_KEY_ID"``), falling back to ``"KMS_KEY_ID"``.
        """
        if self.env_var:
            return self.env_var.upper()
        if self.alias:
            name = self.alias.replace("alias/", "")
            return re.sub(r"[-/]", "_", name).upper() + "_KEY_ID"
        return "KMS_KEY_ID"

    def env_var_value(self):
        """Return the existing key ID string directly, or a CloudFormation ``Ref`` for managed keys."""
        if self.existing_key_id:
            return self.existing_key_id
        return {"Ref": self._logical_id()}

    VALID_PERMISSION_LEVELS = {"crud", "encrypt", "decrypt"}

    def to_policy(self, level: str = "crud") -> list[dict]:
        """Return inline IAM policy for the given permission level (no SAM template for KMS)."""
        action_map = {
            "encrypt": ["kms:Encrypt"],
            "decrypt": ["kms:Decrypt"],
            "crud": ["kms:Encrypt", "kms:Decrypt", "kms:GenerateDataKey", "kms:DescribeKey"],
        }
        return [{
            "Version": "2012-10-17",
            "Statement": [{
                "Effect": "Allow",
                "Action": action_map[level],
                "Resource": self.arn_ref(),
            }],
        }]

    def validate(self) -> list:
        """Return a list of validation error strings; empty list means valid."""
        errors = []
        if self.alias and not re.match(r"^[a-zA-Z0-9/_-]+$", self.alias.replace("alias/", "")):
            errors.append(
                f"alias '{self.alias}' contiene caracteres inválidos "
                "(solo alfanumérico, '-', '_', '/')"
            )
        if self.key_usage not in VALID_KEY_USAGES:
            errors.append(
                f"key_usage='{self.key_usage}' inválido. "
                f"Debe ser: {', '.join(sorted(VALID_KEY_USAGES))}"
            )
        if self.key_spec not in VALID_KEY_SPECS:
            errors.append(
                f"key_spec='{self.key_spec}' inválido. "
                f"Debe ser: {', '.join(sorted(VALID_KEY_SPECS))}"
            )
        if self.enable_rotation and self.key_spec != "SYMMETRIC_DEFAULT":
            errors.append(
                f"enable_rotation=True solo es válido para key_spec='SYMMETRIC_DEFAULT', "
                f"actual: '{self.key_spec}'"
            )
        if self.key_usage == "ENCRYPT_DECRYPT" and self.key_spec.startswith("ECC_"):
            errors.append(
                f"key_spec='{self.key_spec}' no es compatible con key_usage='ENCRYPT_DECRYPT'"
            )
        if self.key_usage == "SIGN_VERIFY" and self.key_spec == "SYMMETRIC_DEFAULT":
            errors.append("key_spec='SYMMETRIC_DEFAULT' no es compatible con key_usage='SIGN_VERIFY'")
        return errors

    def to_cfn(self) -> dict:
        """
        Return a dict of ``{logical_id: resource_dict}`` entries.

        When *alias* is set a companion ``AWS::KMS::Alias`` resource is included.
        Returns an empty dict when ``existing_key_id`` is set.
        """
        if self.existing_key_id:
            return {}

        props = {
            "Description": self.description or f"deployless managed key — {self.alias or 'app'}",
            "Enabled": True,
            "KeyUsage": self.key_usage,
            "KeySpec": self.key_spec,
            "KeyPolicy": {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Sid": "AllowRootAccount",
                        "Effect": "Allow",
                        "Principal": {
                            "AWS": {"Fn::Sub": "arn:aws:iam::${AWS::AccountId}:root"}
                        },
                        "Action": "kms:*",
                        "Resource": "*",
                    }
                ],
            },
        }

        if self.enable_rotation and self.key_spec == "SYMMETRIC_DEFAULT":
            props["EnableKeyRotation"] = True

        resources = {self._logical_id(): {"Type": "AWS::KMS::Key", "Properties": props}}

        if self.alias:
            alias_logical_id = self._logical_id().replace("Key", "") + "KeyAlias"
            alias_name = self.alias if self.alias.startswith("alias/") else f"alias/{self.alias}"
            resources[alias_logical_id] = {
                "Type": "AWS::KMS::Alias",
                "Properties": {
                    "AliasName": alias_name,
                    "TargetKeyId": {"Ref": self._logical_id()},
                },
            }

        if self.deletion_policy and self.deletion_policy != "Delete":
            resources[self._logical_id()]["DeletionPolicy"] = self.deletion_policy

        return resources
