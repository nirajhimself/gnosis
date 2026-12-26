"use client";

import { Line } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement);

export default function AnalyticsChart({ data }: any) {
  const chartData = {
    labels: data.map((d: any) => new Date(d.timestamp).toLocaleTimeString()),
    datasets: [
      {
        label: "Confidence",
        data: data.map((d: any) => d.confidence * 100),
        borderColor: "rgb(75,192,192)",
      },
    ],
  };

  return <Line data={chartData} />;
}
