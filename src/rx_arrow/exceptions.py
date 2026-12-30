# SPDX-License-Identifier: Apache-2.0
"""Errors callers can handle without inspecting backend exception messages."""


class RxArrowError(Exception):
    """Base class for package errors."""


class InvalidNdcError(RxArrowError, ValueError):
    """An NDC is invalid or ambiguous without segment information."""


class BundleError(RxArrowError, ValueError):
    """A bundle or source file is invalid or incompatible."""


class ConceptNotFoundError(RxArrowError, LookupError):
    """No concept matches the supplied identifier or exact name."""


class UnsupportedCapabilityError(RxArrowError, RuntimeError):
    """Requested data or behavior is unavailable in this bundle format."""
