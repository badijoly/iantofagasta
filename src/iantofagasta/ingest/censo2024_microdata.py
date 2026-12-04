"""Extract and index Antofagasta (comuna == 2101) Censo 2024 microdata (personas, hogares, viviendas)
from Cerebro/viv_hog_per_censo2024.zip into DuckDB.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
import duckdb
import pyarrow.parquet as pq
import pyarrow.compute as pc

from iantofagasta.config import DUCKDB_PATH, ROOT_DIR

ZIP_PATH = ROOT_DIR / "Cerebro" / "viv_hog_per_censo2024.zip"


def _extract_antofagasta_table(zf: zipfile.ZipFile, parquet_name: str) -> object:
    """Stream-filter a Censo 2024 parquet file to comuna == 2101 without loading all of Chile into RAM."""
    with zf.open(parquet_name) as f:
        pf = pq.ParquetFile(f)
        batches = []
        for batch in pf.iter_batches(batch_size=100_000):
            col = batch["comuna"]
            # Handle integer or string comuna column
            if str(col.type).startswith(("int", "uint", "float")):
                mask = pc.equal(col, 2101)
            else:
                mask = pc.equal(pc.cast(col, "string"), "2101")
            filtered = batch.filter(mask)
            if filtered.num_rows > 0:
                batches.append(filtered)
        if not batches:
            return pf.schema_arrow.empty_table().to_pandas()
        import pyarrow as pa

        return pa.Table.from_batches(batches).to_pandas()


def ingest_censo2024_microdata(
    zip_path: Path = ZIP_PATH,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, int]:
    """Extract Antofagasta (2101) personas, hogares, and viviendas microdata into DuckDB."""
    if not zip_path.exists():
        raise FileNotFoundError(f"No se encontró {zip_path}")

    counts: dict[str, int] = {}
    with zipfile.ZipFile(zip_path) as zf, duckdb.connect(str(db_path)) as con:
        for pq_name, table_name in [
            ("viviendas_censo2024.parquet", "censo2024_viviendas"),
            ("hogares_censo2024.parquet", "censo2024_hogares"),
            ("personas_censo2024.parquet", "censo2024_personas"),
        ]:
            df = _extract_antofagasta_table(zf, pq_name)
            con.register("tmp_c24", df)
            con.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM tmp_c24")
            counts[table_name] = int(len(df))

    return counts


if __name__ == "__main__":
    print("Censo 2024 microdata Antofagasta (2101):", ingest_censo2024_microdata())
