import React from 'react';
import { createRoot } from 'react-dom/client';
import { Provider } from 'react-redux';
import { legacy_createStore as createStore, combineReducers, applyMiddleware } from 'redux';
import { taskMiddleware } from 'react-palm/tasks';
import keplerGlReducer from '@kepler.gl/reducers';
import App from './App.jsx';

const reducers = combineReducers({ keplerGl: keplerGlReducer });
const store = createStore(reducers, {}, applyMiddleware(taskMiddleware));
createRoot(document.getElementById('root')).render(<Provider store={store}><App /></Provider>);
