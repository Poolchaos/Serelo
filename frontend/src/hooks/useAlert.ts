import { useState, useCallback } from 'react';

interface AlertOptions {
  title?: string;
  message: string;
  variant?: 'success' | 'error' | 'warning' | 'info';
  confirmText?: string;
}

interface AlertState extends AlertOptions {
  isOpen: boolean;
}

export const useAlert = () => {
  const [state, setState] = useState<AlertState>({
    isOpen: false,
    message: '',
    variant: 'info',
  });

  const showAlert = useCallback((options: AlertOptions) => {
    setState({
      isOpen: true,
      ...options,
    });
  }, []);

  const hideAlert = useCallback(() => {
    setState((prev) => ({ ...prev, isOpen: false }));
  }, []);

  return {
    showAlert,
    alertState: state,
    hideAlert,
  };
};
