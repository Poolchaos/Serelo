/**
 * PostsChart Component
 * Displays a line chart showing posts generated over time
 */
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface PostsChartProps {
  data: { date: string; count: number }[];
  days: number;
}

export function PostsChart({ data, days }: PostsChartProps) {
  // Format date for display
  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  };

  // Calculate max value for Y-axis
  const maxValue = Math.max(...data.map(d => d.count), 1);
  const yAxisMax = Math.ceil(maxValue * 1.2);

  return (
    <div className="card">
      <div className="mb-4">
        <h3 className="text-lg font-semibold text-gray-900">Posts Generated</h3>
        <p className="text-sm text-gray-600">Last {days} days</p>
      </div>

      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              dataKey="date"
              tickFormatter={formatDate}
              tick={{ fontSize: 12, fill: '#6b7280' }}
              stroke="#9ca3af"
              tickLine={{ stroke: '#9ca3af' }}
            />
            <YAxis
              allowDecimals={false}
              domain={[0, yAxisMax]}
              tick={{ fontSize: 12, fill: '#6b7280' }}
              stroke="#9ca3af"
              tickLine={{ stroke: '#9ca3af' }}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#ffffff',
                border: '1px solid #e5e7eb',
                borderRadius: '0.5rem',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
              }}
              labelFormatter={(label) => formatDate(label as string)}
              formatter={(value: number) => [value, 'Posts']}
            />
            <Line
              type="monotone"
              dataKey="count"
              stroke="#3b82f6"
              strokeWidth={2}
              dot={{ fill: '#3b82f6', r: 4 }}
              activeDot={{ r: 6 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
