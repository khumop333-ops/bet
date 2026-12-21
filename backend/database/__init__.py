"""EdgeFootball AI — database layer (Supabase)."""

from .connection import SupabaseClient, get_client, DatabaseConfigError

__all__ = ["SupabaseClient", "get_client", "DatabaseConfigError"]
