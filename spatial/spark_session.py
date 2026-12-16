"""Start a local Spark session with Sedona (the map-aware add-on) switched on."""
import os
import sys

from sedona.spark import SedonaContext

SEDONA_VERSION = "1.9.1"
SPARK_SERIES = "3.5"        # must match pyspark==3.5.x in requirements-spark.txt
GEOTOOLS_VERSION = "33.5"   # from the Sedona install page for this Sedona version


def get_sedona(app_name="geopulse", driver_memory="4g"):
    # Make Spark's helper processes use the SAME Python as this script (matters on Windows)
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

    # Required by Hadoop/Spark on Windows for local-mode file operations.
    hadoop_home = os.environ.get("HADOOP_HOME", r"C:\hadoop")
    if os.path.isfile(os.path.join(hadoop_home, "bin", "winutils.exe")):
        os.environ["HADOOP_HOME"] = hadoop_home
        os.environ["hadoop.home.dir"] = hadoop_home

    config = (
        SedonaContext.builder()
        .appName(app_name)
        .master("local[*]")                       # use all CPU cores of this laptop
        .config("spark.driver.memory", driver_memory)
        .config(
            "spark.jars.packages",
            f"org.apache.sedona:sedona-spark-{SPARK_SERIES}_2.12:{SEDONA_VERSION},"
            f"org.datasyslab:geotools-wrapper:{SEDONA_VERSION}-{GEOTOOLS_VERSION}",
        )
        .config(
            "spark.jars.repositories",
            "https://artifacts.unidata.ucar.edu/repository/unidata-all",
        )
        .getOrCreate()
    )
    return SedonaContext.create(config)


if __name__ == "__main__":
    # Smoke test:  python spatial/spark_session.py
    s = get_sedona()
    s.sql("SELECT ST_AsText(ST_Point(116.31, 39.99)) AS point").show(truncate=False)
    print("Sedona is working.")
