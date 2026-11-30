"""eurofilings: financial statements of European listed companies from their ESEF annual reports."""

from .client import VERSION as __version__
from .client import set_identity
from .company import Company
from .export import export_index
