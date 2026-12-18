import { useEffect, useState } from 'react';
import { Bot, Activity, CheckCircle, XCircle, Clock, Percent, BarChart3 } from 'lucide-react';
import { api } from '../lib/api';

interface AnalyticsData {
  metrics: {
    active_agents: number;
    running_workflows: number;
    completed_workflows: number;
    failed_executions: number;
    approval_requests: number;
    success_rate: number;
    utilization: number;
  };
  recent_executions: Array<{
    id: string;
    task_id: string;
    task_title: string;
    worker_name: string;
    status: string;
    created_at: string;
  }>;
}

export function AgentsPage() {
  const [data, setData] = useState<AnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    try {
      const res = await api.get('/api/workforce/analytics');
      setData(res.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
    const interval = setInterval(fetchAnalytics, 5000); // Poll every 5 seconds for real-time updates
    return () => clearInterval(interval);
  }, []);

  if (loading && !data) {
    return (
      <div className="flex h-full items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="p-8 text-center text-gray-500">
        Failed to load AI Workforce Analytics.
      </div>
    );
  }

  const { metrics, recent_executions } = data;

  const statCards = [
    {
      title: 'Active Agents',
      value: metrics.active_agents,
      icon: <Bot className="h-6 w-6 text-indigo-500" />,
      color: 'bg-indigo-50 dark:bg-indigo-500/10',
      border: 'border-indigo-100 dark:border-indigo-500/20'
    },
    {
      title: 'Running Workflows',
      value: metrics.running_workflows,
      icon: <Activity className="h-6 w-6 text-blue-500 animate-pulse" />,
      color: 'bg-blue-50 dark:bg-blue-500/10',
      border: 'border-blue-100 dark:border-blue-500/20'
    },
    {
      title: 'Approval Requests',
      value: metrics.approval_requests,
      icon: <Clock className="h-6 w-6 text-yellow-500" />,
      color: 'bg-yellow-50 dark:bg-yellow-500/10',
      border: 'border-yellow-100 dark:border-yellow-500/20'
    },
    {
      title: 'Success Rate',
      value: `${metrics.success_rate}%`,
      icon: <CheckCircle className="h-6 w-6 text-emerald-500" />,
      color: 'bg-emerald-50 dark:bg-emerald-500/10',
      border: 'border-emerald-100 dark:border-emerald-500/20'
    },
    {
      title: 'Agent Utilization',
      value: `${metrics.utilization}%`,
      icon: <BarChart3 className="h-6 w-6 text-purple-500" />,
      color: 'bg-purple-50 dark:bg-purple-500/10',
      border: 'border-purple-100 dark:border-purple-500/20'
    },
    {
      title: 'Failed Executions',
      value: metrics.failed_executions,
      icon: <XCircle className="h-6 w-6 text-red-500" />,
      color: 'bg-red-50 dark:bg-red-500/10',
      border: 'border-red-100 dark:border-red-500/20'
    }
  ];

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'COMPLETED':
      case 'APPROVED':
        return <span className="px-2 py-1 text-xs font-medium rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800">Completed</span>;
      case 'RUNNING':
      case 'PENDING':
        return <span className="px-2 py-1 text-xs font-medium rounded-full bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400 border border-blue-200 dark:border-blue-800 flex items-center gap-1"><span className="w-1.5 h-1.5 rounded-full bg-blue-500 animate-pulse"></span>Running</span>;
      case 'PENDING_APPROVAL':
        return <span className="px-2 py-1 text-xs font-medium rounded-full bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-400 border border-yellow-200 dark:border-yellow-800">Pending Approval</span>;
      case 'FAILED':
      case 'REJECTED':
        return <span className="px-2 py-1 text-xs font-medium rounded-full bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-400 border border-red-200 dark:border-red-800">Failed</span>;
      default:
        return <span className="px-2 py-1 text-xs font-medium rounded-full bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300">{status}</span>;
    }
  };

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-3">
            <Bot className="h-8 w-8 text-indigo-500" />
            AI Workforce Dashboard
          </h1>
          <p className="text-gray-500 dark:text-gray-400 mt-1">
            Real-time monitoring of autonomous agents and workflows
          </p>
        </div>
        <div className="flex items-center gap-2 text-sm text-gray-500 dark:text-gray-400 bg-white dark:bg-gray-800 px-4 py-2 rounded-full border border-gray-200 dark:border-gray-700 shadow-sm">
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500"></span>
          </span>
          Live Sync Active
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {statCards.map((stat, i) => (
          <div
            key={i}
            className={`rounded-2xl p-6 border ${stat.border} ${stat.color} shadow-sm backdrop-blur-sm transition-all hover:scale-105 duration-200`}
          >
            <div className="flex justify-between items-start">
              <div className="bg-white dark:bg-gray-800 p-2 rounded-xl shadow-sm">
                {stat.icon}
              </div>
            </div>
            <div className="mt-4">
              <h3 className="text-sm font-medium text-gray-600 dark:text-gray-300">
                {stat.title}
              </h3>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">
                {stat.value}
              </p>
            </div>
          </div>
        ))}
      </div>

      <div className="bg-white dark:bg-gray-800 rounded-2xl border border-gray-200 dark:border-gray-700 shadow-sm overflow-hidden">
        <div className="px-6 py-5 border-b border-gray-200 dark:border-gray-700">
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
            Recent Executions
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs text-gray-500 dark:text-gray-400 uppercase bg-gray-50 dark:bg-gray-800/50">
              <tr>
                <th className="px-6 py-4 font-medium">Task / Objective</th>
                <th className="px-6 py-4 font-medium">Agent</th>
                <th className="px-6 py-4 font-medium">Status</th>
                <th className="px-6 py-4 font-medium text-right">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200 dark:divide-gray-700">
              {recent_executions.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-6 py-8 text-center text-gray-500">
                    No recent executions found.
                  </td>
                </tr>
              ) : (
                recent_executions.map((exec) => (
                  <tr key={exec.id} className="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
                    <td className="px-6 py-4">
                      <p className="font-medium text-gray-900 dark:text-white line-clamp-1">{exec.task_title}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">Task ID: {exec.task_id.slice(0, 8)}...</p>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-2">
                        <div className="w-6 h-6 rounded-full bg-indigo-100 dark:bg-indigo-900/50 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
                          <Bot className="h-3 w-3" />
                        </div>
                        <span className="font-medium text-gray-700 dark:text-gray-300">{exec.worker_name}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      {getStatusBadge(exec.status)}
                    </td>
                    <td className="px-6 py-4 text-right text-gray-500 dark:text-gray-400">
                      {new Date(exec.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
