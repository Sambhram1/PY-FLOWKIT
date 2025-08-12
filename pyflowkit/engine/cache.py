"""Caching system for PyFlowKit using DuckDB."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

import duckdb
from rich.console import Console

console = Console()


class CacheManager:
    """Manages caching of step execution results using DuckDB.
    
    Uses content-based cache keys to automatically invalidate cache
    when step configuration or inputs change.
    """

    def __init__(self, cache_dir: Path = Path("cache")) -> None:
        """Initialize the cache manager.
        
        Args:
            cache_dir: Directory to store cache files
        """
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(exist_ok=True)
        
        self.db_path = self.cache_dir / "pipeline_cache.db"
        self._init_database()

    def _init_database(self) -> None:
        """Initialize the cache database schema."""
        with duckdb.connect(str(self.db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS step_cache (
                    cache_key VARCHAR PRIMARY KEY,
                    step_id VARCHAR NOT NULL,
                    step_type VARCHAR NOT NULL,
                    inputs_hash VARCHAR NOT NULL,
                    config_hash VARCHAR NOT NULL,
                    outputs JSON NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    accessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes for better performance
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_step_id 
                ON step_cache(step_id)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_step_type 
                ON step_cache(step_type)
            """)

    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve cached result by cache key.
        
        Args:
            cache_key: Cache key to look up
            
        Returns:
            Cached outputs or None if not found
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                # Update access time and get result
                result = conn.execute("""
                    UPDATE step_cache 
                    SET accessed_at = CURRENT_TIMESTAMP 
                    WHERE cache_key = ?
                    RETURNING outputs
                """, [cache_key]).fetchone()
                
                if result:
                    return json.loads(result[0])
                
        except Exception as e:
            console.print(f"Cache read error: {e}", style="yellow")
        
        return None

    def put(
        self,
        cache_key: str,
        step_id: str,
        step_type: str,
        inputs: Dict[str, Any],
        config: Dict[str, Any],
        outputs: Dict[str, Any],
    ) -> None:
        """Store result in cache.
        
        Args:
            cache_key: Cache key for the result
            step_id: ID of the step
            step_type: Type of the step
            inputs: Step inputs
            config: Step configuration
            outputs: Step outputs to cache
        """
        try:
            import hashlib
            
            # Create hashes for inputs and config
            inputs_hash = hashlib.sha256(
                json.dumps(inputs, sort_keys=True).encode()
            ).hexdigest()
            
            config_hash = hashlib.sha256(
                json.dumps(config, sort_keys=True).encode()
            ).hexdigest()
            
            with duckdb.connect(str(self.db_path)) as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO step_cache 
                    (cache_key, step_id, step_type, inputs_hash, config_hash, outputs)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, [
                    cache_key,
                    step_id,
                    step_type,
                    inputs_hash,
                    config_hash,
                    json.dumps(outputs)
                ])
                
        except Exception as e:
            console.print(f"Cache write error: {e}", style="yellow")

    def invalidate_step(self, step_id: str) -> int:
        """Invalidate all cache entries for a specific step.
        
        Args:
            step_id: ID of the step to invalidate
            
        Returns:
            Number of cache entries removed
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                result = conn.execute("""
                    DELETE FROM step_cache WHERE step_id = ?
                """, [step_id])
                return result.fetchdf().shape[0] if result else 0
                
        except Exception as e:
            console.print(f"Cache invalidation error: {e}", style="yellow")
            return 0

    def clear(self) -> int:
        """Clear all cache entries.
        
        Returns:
            Number of cache entries removed
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                result = conn.execute("SELECT COUNT(*) FROM step_cache").fetchone()
                count = result[0] if result else 0
                
                conn.execute("DELETE FROM step_cache")
                return count
                
        except Exception as e:
            console.print(f"Cache clear error: {e}", style="yellow")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                # Get basic stats
                result = conn.execute("""
                    SELECT 
                        COUNT(*) as total_entries,
                        COUNT(DISTINCT step_id) as unique_steps,
                        COUNT(DISTINCT step_type) as unique_types,
                        MIN(created_at) as oldest_entry,
                        MAX(created_at) as newest_entry
                    FROM step_cache
                """).fetchone()
                
                if not result:
                    return {"total_entries": 0}
                
                stats = {
                    "total_entries": result[0],
                    "unique_steps": result[1],
                    "unique_types": result[2],
                    "oldest_entry": result[3],
                    "newest_entry": result[4],
                }
                
                # Get step type breakdown
                type_counts = conn.execute("""
                    SELECT step_type, COUNT(*) as count
                    FROM step_cache
                    GROUP BY step_type
                    ORDER BY count DESC
                """).fetchall()
                
                stats["by_type"] = {row[0]: row[1] for row in type_counts}
                
                # Get database file size
                if self.db_path.exists():
                    stats["cache_size_bytes"] = self.db_path.stat().st_size
                else:
                    stats["cache_size_bytes"] = 0
                
                return stats
                
        except Exception as e:
            console.print(f"Cache stats error: {e}", style="yellow")
            return {"error": str(e)}

    def cleanup_old_entries(self, days: int = 30) -> int:
        """Remove cache entries older than specified days.
        
        Args:
            days: Number of days after which to remove entries
            
        Returns:
            Number of entries removed
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                result = conn.execute("""
                    DELETE FROM step_cache 
                    WHERE created_at < CURRENT_TIMESTAMP - INTERVAL ? DAY
                """, [days])
                return result.fetchdf().shape[0] if result else 0
                
        except Exception as e:
            console.print(f"Cache cleanup error: {e}", style="yellow")
            return 0

    def export_cache(self, output_path: Path) -> None:
        """Export cache to JSON file.
        
        Args:
            output_path: Path to write the export file
        """
        try:
            with duckdb.connect(str(self.db_path)) as conn:
                result = conn.execute("""
                    SELECT cache_key, step_id, step_type, outputs, created_at
                    FROM step_cache
                    ORDER BY created_at DESC
                """).fetchall()
                
                export_data = []
                for row in result:
                    export_data.append({
                        "cache_key": row[0],
                        "step_id": row[1],
                        "step_type": row[2],
                        "outputs": json.loads(row[3]),
                        "created_at": str(row[4]),
                    })
                
                with open(output_path, "w") as f:
                    json.dump(export_data, f, indent=2)
                
                console.print(f"Cache exported to {output_path}", style="green")
                
        except Exception as e:
            console.print(f"Cache export error: {e}", style="red")

    def __repr__(self) -> str:
        """String representation of the cache manager."""
        stats = self.get_stats()
        return f"CacheManager(entries={stats.get('total_entries', 0)})"
