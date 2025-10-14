import { useOutletContext, useParams, Navigate } from 'react-router-dom';
import { useUserPlan } from '../../hooks/useUserPlan';
import { BulkGenerationComponent } from '../../components/BulkGenerationComponent';
import { ProjectContextType } from './ProjectLayout';
import { CreditCard, Zap } from 'lucide-react';
import { Link } from 'react-router-dom';

/**
 * ProjectBulk Component
 *
 * Bulk CSV generation page (nested in ProjectLayout).
 * Requires Starter or Pro plan.
 * Route: /projects/:id/bulk
 */
export function ProjectBulk() {
  const { projectId } = useParams<{ projectId: string }>();
  useOutletContext<ProjectContextType>(); // Access shared project context
  const { subscription, plans } = useUserPlan();

  // Check if user has access to bulk generation
  const hasAccess = subscription && (subscription.plan_type === 'starter' || subscription.plan_type === 'pro');
  const currentPlan = subscription?.plan_type || 'free';

  // If free plan, show upgrade prompt
  if (!hasAccess) {
    const starterPlan = plans.find(p => p.plan_type === 'starter');
    const proPlan = plans.find(p => p.plan_type === 'pro');

    return (
      <div className="max-w-4xl mx-auto">
        <div className="card border-2 border-purple-200 bg-gradient-to-br from-purple-50 to-blue-50">
          {/* Lock Icon */}
          <div className="text-center mb-6">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-purple-100 rounded-full mb-4">
              <Zap className="w-8 h-8 text-purple-600" />
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">
              Bulk Generation - Pro Feature
            </h2>
            <p className="text-gray-600 max-w-2xl mx-auto">
              Generate multiple posts at once by uploading a CSV file. Save time and scale your content creation effortlessly.
            </p>
          </div>

          {/* Current Plan Notice */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
            <div className="flex items-start gap-3">
              <CreditCard className="w-5 h-5 text-yellow-600 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="font-semibold text-gray-900 mb-1">
                  Current Plan: <span className="capitalize">{currentPlan}</span>
                </h3>
                <p className="text-sm text-gray-700">
                  Bulk generation is available on Starter and Pro plans. Upgrade to unlock this feature.
                </p>
              </div>
            </div>
          </div>

          {/* Features Included */}
          <div className="mb-6">
            <h3 className="font-semibold text-gray-900 mb-3">What you'll get:</h3>
            <ul className="space-y-2">
              <li className="flex items-start gap-2">
                <span className="text-green-600 mt-1">✓</span>
                <span className="text-gray-700">Upload CSV files with multiple topics and settings</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-600 mt-1">✓</span>
                <span className="text-gray-700">Generate 10, 50, or 100+ posts in one batch</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-600 mt-1">✓</span>
                <span className="text-gray-700">Customize voice, length, and instructions per post</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-600 mt-1">✓</span>
                <span className="text-gray-700">Track progress with real-time batch monitoring</span>
              </li>
              <li className="flex items-start gap-2">
                <span className="text-green-600 mt-1">✓</span>
                <span className="text-gray-700">Export results in bulk (CSV, ZIP)</span>
              </li>
            </ul>
          </div>

          {/* Plan Options */}
          <div className="grid md:grid-cols-2 gap-4 mb-6">
            {starterPlan && (
              <div className="border-2 border-purple-300 rounded-lg p-4 bg-white">
                <div className="text-sm font-semibold text-purple-600 mb-1">{starterPlan.name}</div>
                <div className="text-3xl font-bold text-gray-900 mb-2">
                  R{starterPlan.price}
                  <span className="text-sm font-normal text-gray-600">/month</span>
                </div>
                <ul className="text-sm text-gray-600 space-y-1 mb-4">
                  <li>✓ {starterPlan.post_limit} posts/month</li>
                  <li>✓ Bulk generation</li>
                  <li>✓ All AI features</li>
                </ul>
              </div>
            )}

            {proPlan && (
              <div className="border-2 border-blue-500 rounded-lg p-4 bg-blue-50 relative">
                {proPlan.is_popular && (
                  <div className="absolute -top-3 left-1/2 transform -translate-x-1/2">
                    <span className="bg-blue-600 text-white text-xs font-bold px-3 py-1 rounded-full">
                      POPULAR
                    </span>
                  </div>
                )}
                <div className="text-sm font-semibold text-blue-600 mb-1">{proPlan.name}</div>
                <div className="text-3xl font-bold text-gray-900 mb-2">
                  R{proPlan.price}
                  <span className="text-sm font-normal text-gray-600">/month</span>
                </div>
                <ul className="text-sm text-gray-600 space-y-1 mb-4">
                  <li>✓ {proPlan.post_limit} posts/month</li>
                  <li>✓ Unlimited bulk generation</li>
                  <li>✓ Priority support</li>
                </ul>
              </div>
            )}
          </div>

          {/* CTA Buttons */}
          <div className="flex gap-3 justify-center">
            <Link
              to="/billing"
              className="btn btn-primary flex items-center gap-2"
            >
              <Zap className="w-4 h-4" />
              Upgrade Now
            </Link>
            <Link
              to={`/projects/${projectId}`}
              className="btn btn-secondary"
            >
              Back to Overview
            </Link>
          </div>
        </div>
      </div>
    );
  }

  // User has access - show bulk generator
  if (!projectId) return <Navigate to="/dashboard" replace />;

  return (
    <div className="max-w-6xl mx-auto">
      <BulkGenerationComponent
        projectId={projectId}
        onJobCreated={(jobResponse) => {
          console.log('Bulk job created:', jobResponse);
        }}
      />
    </div>
  );
}
