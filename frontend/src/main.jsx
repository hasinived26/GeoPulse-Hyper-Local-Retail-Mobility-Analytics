import React from 'react';
import { createRoot } from 'react-dom/client';
import { Provider } from 'react-redux';
import { applyMiddleware, combineReducers, compose, createStore } from 'redux';
import keplerGlReducer, { enhanceReduxMiddleware } from '@kepler.gl/reducers';
import App from './App.jsx';

// Kepler.gl keeps the whole map (layers, filters, data) inside a Redux store.
const reducers = combineReducers({ keplerGl: keplerGlReducer });
const store = createStore(reducers, {}, compose(applyMiddleware(...enhanceReduxMiddleware([]))));

createRoot(document.getElementById('root')).render(
  <Provider store={store}>
    <App />
  </Provider>
);
