"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function PriceChart({
  history,
  forecast,
}: {
  history: Array<{ date: string; price: number }>;
  forecast: number[];
}) {
  const combined = [
    ...history.map((point) => ({
      label: point.date,
      historical: point.price,
      forecast: null,
    })),
    ...forecast.map((value, index) => ({
      label: `F+${index + 1}`,
      historical: null,
      forecast: value,
    })),
  ];

  return (
    <div className="chart-shell">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={combined}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d8d0bf" />
          <XAxis dataKey="label" />
          <YAxis />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="historical" stroke="#0f7b6c" strokeWidth={3} dot />
          <Line type="monotone" dataKey="forecast" stroke="#e3a93b" strokeDasharray="5 5" strokeWidth={3} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
