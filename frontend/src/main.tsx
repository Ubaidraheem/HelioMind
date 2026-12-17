import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import App from './App';
import '@fontsource-variable/inter';
import '@fontsource-variable/plus-jakarta-sans';
import { applyDesignTokens } from './design/theme';
import './index.css';

applyDesignTokens();
const container = document.getElementById('root');

if (!container) {
  throw new Error('The application root element is missing.');
}

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
