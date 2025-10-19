import { useState, FormEvent, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { authService } from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import { OAuthButtonGroup, OAuthDivider } from '../components/OAuthButton';
import { OAuthProvider } from '../services/oauthService';
import toast from 'react-hot-toast';

export function RegisterPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [loading, setLoading] = useState(false);
  const [oauthLoading, setOAuthLoading] = useState(false);
  const [error, setError] = useState('');
  const [passwordsMatch, setPasswordsMatch] = useState(true);
  const navigate = useNavigate();
  const { login, loginWithOAuth } = useAuth();

  useEffect(() => {
    // Set page title
    document.title = 'Register - Serelo';
  }, []);

  useEffect(() => {
    // Check if passwords match
    if (confirmPassword) {
      setPasswordsMatch(password === confirmPassword);
    }
  }, [password, confirmPassword]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    // Validate passwords match
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    // Validate password strength
    if (password.length < 8) {
      setError('Password must be at least 8 characters long');
      return;
    }

    setLoading(true);

    try {
      await authService.register({
        email,
        password,
        first_name: firstName,
        last_name: lastName
      });

      // After successful registration, login with email and password using AuthContext
      await login(email, password);
      toast.success('Welcome to Serelo! Your account has been created.');
      navigate('/dashboard');
    } catch (err) {
      // Properly extract error message
      if (err instanceof Error) {
        setError(err.message);
      } else if (typeof err === 'object' && err !== null && 'message' in err) {
        setError(String((err as { message: unknown }).message));
      } else if (typeof err === 'string') {
        setError(err);
      } else {
        setError('Registration failed. Please try again.');
      }
      console.error('[Register] Error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleOAuthSignup = async (provider: OAuthProvider) => {
    setError('');
    setOAuthLoading(true);

    try {
      const response = await loginWithOAuth(provider);

      // Show appropriate success message based on scenario
      if (response.scenario === 'new_user') {
        toast.success('Welcome to Serelo! Your account has been created.');
      } else {
        toast.success('Welcome back! You already have an account.');
      }

      // Navigate after successful OAuth signup
      navigate('/dashboard');
    } catch (err) {
      // Properly extract error message
      let errorMessage = 'Sign up failed. Please try again.';

      if (err instanceof Error) {
        errorMessage = err.message;
      } else if (typeof err === 'object' && err !== null && 'message' in err) {
        errorMessage = String((err as { message: unknown }).message);
      } else if (typeof err === 'string') {
        errorMessage = err;
      }

      setError(errorMessage);
      toast.error(errorMessage);
      console.error('[Register] OAuth Error:', err);
    } finally {
      setOAuthLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4">
      <div className="card max-w-md w-full shadow-lg border-0">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Create Account</h1>
          <p className="text-gray-600">Get started with Serelo today</p>
        </div>

        {/* OAuth Buttons */}
        <div className="mb-6">
          <OAuthButtonGroup
            providers={['google', 'github']}
            onInitiate={handleOAuthSignup}
            disabled={loading || oauthLoading}
            variant="signup"
          />
        </div>

        <OAuthDivider />

        <form onSubmit={handleSubmit} className="space-y-4" data-testid="register-form">
          <div>
            <label htmlFor="firstName" className="block text-sm font-medium text-gray-700 mb-1">
              First Name
            </label>
            <input
              id="firstName"
              name="firstName"
              type="text"
              value={firstName}
              onChange={(e) => setFirstName(e.target.value)}
              className="input"
              placeholder="Enter your first name"
              required
              disabled={loading}
            />
          </div>

          <div>
            <label htmlFor="lastName" className="block text-sm font-medium text-gray-700 mb-1">
              Last Name
            </label>
            <input
              id="lastName"
              name="lastName"
              type="text"
              value={lastName}
              onChange={(e) => setLastName(e.target.value)}
              className="input"
              placeholder="Enter your last name"
              required
              disabled={loading}
            />
          </div>

          <div>
            <label htmlFor="email" id="email-label" className="block text-sm font-medium text-gray-700 mb-1">
              Email
            </label>
            <input
              id="email"
              name="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="input"
              placeholder="Enter your email"
              required
              disabled={loading}
              aria-labelledby="email-label"
              aria-invalid={error ? 'true' : 'false'}
              aria-describedby={error ? 'register-error' : undefined}
            />
          </div>

          <div>
            <label htmlFor="password" id="password-label" className="block text-sm font-medium text-gray-700 mb-1">
              Password
            </label>
            <input
              id="password"
              name="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="input"
              placeholder="Enter your password (min 8 characters)"
              required
              minLength={8}
              disabled={loading}
              aria-labelledby="password-label"
              aria-invalid={error || !passwordsMatch ? 'true' : 'false'}
              aria-describedby={error ? 'register-error' : undefined}
            />
          </div>

          <div>
            <label htmlFor="confirmPassword" id="confirmPassword-label" className="block text-sm font-medium text-gray-700 mb-1">
              Confirm Password
            </label>
            <input
              id="confirmPassword"
              name="confirmPassword"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className={`input ${
                passwordsMatch ? '' : 'border-red-300 focus:ring-red-500 focus:border-red-500'
              }`}
              placeholder="Confirm your password"
              required
              disabled={loading}
              aria-labelledby="confirmPassword-label"
              aria-invalid={!passwordsMatch && confirmPassword ? 'true' : 'false'}
              aria-describedby={!passwordsMatch && confirmPassword ? 'password-mismatch-error' : error ? 'register-error' : undefined}
            />
            {!passwordsMatch && confirmPassword && (
              <p id="password-mismatch-error" className="mt-1 text-xs text-red-600" role="alert" aria-live="polite">
                Passwords do not match
              </p>
            )}
          </div>

          {error && (
            <div
              id="register-error"
              className="error alert-error bg-red-50 border border-red-200 rounded-md p-4"
              data-testid="error-message"
              role="alert"
              aria-live="assertive"
            >
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">
                    Registration Error
                  </h3>
                  <div className="mt-1 text-sm text-red-700">
                    {error}
                  </div>
                </div>
              </div>
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary w-full"
            disabled={loading || !passwordsMatch}
          >
            {loading ? 'Creating account...' : 'Register'}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-gray-600">
          Already have an account?{' '}
          <Link to="/login" className="text-blue-600 hover:text-blue-700 font-medium">
            Login
          </Link>
        </p>
      </div>
    </div>
  );
}
