import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import App from './App.tsx';
import { AuthProvider } from './auth.tsx';
import { AuthGate } from './AuthGate.tsx';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode><AuthProvider><AuthGate roles={['clinician', 'admin']}><App /></AuthGate></AuthProvider></StrictMode>,
);
