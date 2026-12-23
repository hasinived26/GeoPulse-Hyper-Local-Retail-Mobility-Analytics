import { HEX_COLORS, ORANGE_RGB, OLIVE_RGB, TEXT_RGB, CARD_RGB } from './theme.js';

export const KEPLER_ID = 'geopulse';
export const HEX_DATASET = 'hex_hourly';
export const STORE_DATASET = 'stores';
export const HEX_LAYER_ID = 'hex-layer';
export const STORE_LAYER_ID = 'store-layer';

const HEX_COLOR_RANGE = {
  name: 'GeoPulse olive',
  type: 'sequential',
  category: 'Custom',
  colors: HEX_COLORS,
};

const ORANGE_RANGE = {
  name: 'GeoPulse orange',
  type: 'sequential',
  category: 'Custom',
  colors: ['#F6DFC3', '#EDB98A', '#D9822B'],
};

// The whole map, described in code: no clicking in a side panel needed.
// center = [lat, lon]; withPeriodFilter = false when the CSV has no "period" column yet.
export function buildConfig({ center = [39.979, 116.329], withPeriodFilter = true } = {}) {
  const filters = withPeriodFilter
    ? [{
        dataId: [HEX_DATASET],
        id: 'period-filter',
        name: ['period'],
        type: 'multiSelect',
        value: ['morning'],
        enlarged: false,
        plotType: { type: 'histogram' },
        animationWindow: 'free',
        yAxis: null,
        speed: 1,
      }]
    : [];

  return {
    version: 'v1',
    config: {
      visState: {
        filters,
        layers: [
          {
            id: HEX_LAYER_ID,
            type: 'hexagonId',
            config: {
              dataId: HEX_DATASET,
              label: 'People per hexagon',
              color: OLIVE_RGB,
              highlightColor: [...ORANGE_RGB, 255], // hovered hexagon turns orange
              columns: { hex_id: 'hex_id' },
              isVisible: true,
              visConfig: {
                opacity: 0.88,
                colorRange: HEX_COLOR_RANGE,
                coverage: 0.92,
                enable3d: true,
                sizeRange: [0, 500],
                coverageRange: [0, 1],
                elevationScale: 4,
                enableElevationZoomFactor: true,
                filled: true,
                outline: false,
              },
              hidden: false,
              textLabel: [],
            },
            visualChannels: {
              colorField: { name: 'unique_visitors', type: 'integer' },
              colorScale: 'quantile',
              strokeColorField: null,
              strokeColorScale: 'quantile',
              sizeField: { name: 'unique_visitors', type: 'integer' },
              sizeScale: 'linear',
              coverageField: null,
              coverageScale: 'linear',
            },
          },
          {
            id: STORE_LAYER_ID,
            type: 'point',
            config: {
              dataId: STORE_DATASET,
              label: 'Store circles (500 m)',
              color: ORANGE_RGB,
              highlightColor: [...ORANGE_RGB, 255],
              columns: { lat: 'lat', lng: 'lon', altitude: null },
              isVisible: true,
              visConfig: {
                radius: 500,
                fixedRadius: true,
                opacity: 0.16,
                outline: true,
                thickness: 2,
                strokeColor: ORANGE_RGB,
                colorRange: ORANGE_RANGE,
                strokeColorRange: ORANGE_RANGE,
                radiusRange: [0, 50],
                filled: true,
              },
              hidden: false,
              textLabel: [{
                field: { name: 'name', type: 'string' },
                color: TEXT_RGB,
                size: 20,
                offset: [0, 0],
                anchor: 'middle',
                alignment: 'center',
                outlineWidth: 4,
                outlineColor: [...CARD_RGB, 255],
                background: false,
                backgroundColor: [0, 0, 0, 255],
              }],
            },
            visualChannels: {
              colorField: null,
              colorScale: 'quantile',
              strokeColorField: null,
              strokeColorScale: 'quantile',
              sizeField: null,
              sizeScale: 'linear',
            },
          },
        ],
        interactionConfig: {
          tooltip: {
            fieldsToShow: {
              [HEX_DATASET]: [{ name: 'unique_visitors', format: null }],
              [STORE_DATASET]: [{ name: 'name', format: null }],
            },
            compareMode: false,
            compareType: 'absolute',
            enabled: true,
          },
          brush: { size: 0.5, enabled: false },
          geocoder: { enabled: false },
          coordinate: { enabled: false },
        },
        layerBlending: 'normal',
        overlayBlending: 'normal',
        splitMaps: [],
        animationConfig: { currentTime: null, speed: 1 },
      },
      mapState: {
        bearing: -12,
        dragRotate: true,
        latitude: center[0],
        longitude: center[1],
        pitch: 48,
        zoom: 13.4,
        isSplit: false,
      },
      mapStyle: {
        styleType: 'voyager', // warm light base map; free, no Mapbox token needed
        topLayerGroups: {},
        visibleLayerGroups: { label: true, road: true, border: false, building: true, water: true, land: true, '3d building': false },
        threeDBuildingColor: [224, 217, 196],
        backgroundColor: [244, 238, 223],
        mapStyles: {},
      },
    },
  };
}
