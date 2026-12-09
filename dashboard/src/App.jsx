import React, { useEffect } from 'react';
import { useDispatch } from 'react-redux';
import KeplerGl from '@kepler.gl/components';
import { addDataToMap } from '@kepler.gl/actions';
import { processCsvData } from '@kepler.gl/processors';

// Reads /data/hex_footfall.csv (columns: hex_id, hour_ts, unique_visitors) and /data/stores.csv.
// Kepler detects `hex_id` as an H3 layer and `hour_ts` as a time field (24-hour slider).
const TOKEN = import.meta.env.VITE_MAPBOX_TOKEN || '';

export default function App() {
  const dispatch = useDispatch();
  useEffect(() => {
    (async () => {
      const [hex, stores] = await Promise.all(
        ['/data/hex_footfall.csv', '/data/stores.csv'].map((u) => fetch(u).then((r) => r.text()))
      );
      dispatch(addDataToMap({
        datasets: [
          { info: { id: 'hex_footfall', label: 'Hourly footfall (H3)' }, data: processCsvData(hex) },
          { info: { id: 'stores', label: 'Stores' }, data: processCsvData(stores) }
        ],
        option: { centerMap: true, readOnly: false },
        config: { mapState: { pitch: 45 } }
      }));
    })();
  }, [dispatch]);

  return (
    <KeplerGl id="geopulse" mapboxApiAccessToken={TOKEN}
      width={window.innerWidth} height={window.innerHeight} />
  );
}
