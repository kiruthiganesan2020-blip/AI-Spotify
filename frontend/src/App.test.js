import { render, screen } from '@testing-library/react';
import '@testing-library/jest-dom';
import App from './App';

test('renders the login screen with demo mode', () => {
  render(<App />);

  expect(screen.getByText(/Music that listens back/i)).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /Continue in demo mode/i })).toBeInTheDocument();
});
