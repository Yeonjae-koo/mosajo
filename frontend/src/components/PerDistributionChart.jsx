import React, { useMemo } from "react";
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis,
  CartesianGrid, Tooltip, ReferenceLine, Scatter
} from "recharts";

function normalPdf(x, mean, std) {
  const z = (x - mean) / std;
  return (1 / (std * Math.sqrt(2 * Math.PI))) * Math.exp(-0.5 * z * z);
}
function linspace(min, max, n = 200) {
  const step = (max - min) / (n - 1);
  return Array.from({ length: n }, (_, i) => min + i * step);
}

export default function PerDistributionChart({
  mean, std, current, expected, domain, height = 160
}) {
  const s = std || Math.max(0.001, mean * 0.15);
  const [xmin, xmax] = useMemo(() => {
    if (domain && domain.length === 2) return domain;
    return [mean - 4 * s, mean + 4 * s];
  }, [domain, mean, s]);

  const data = useMemo(() => {
    const xs = linspace(xmin, xmax, 240);
    const ys = xs.map((x) => normalPdf(x, mean, s));
    const ymax = Math.max(...ys) || 1;
    return xs.map((x, i) => ({ x, y: ys[i] / ymax }));
  }, [xmin, xmax, mean, s]);

  const points = useMemo(() => {
    const yAt = (x) => {
      const y = normalPdf(x, mean, s);
      const ymax = normalPdf(mean, mean, s) || 1;
      return y / ymax;
    };
    return [
      { x: current, y: yAt(current), name: "현재 PER" },
      { x: expected, y: yAt(expected), name: "예측 PER" },
    ];
  }, [current, expected, mean, s]);

  const tickFormatter = (v) => (v % 1 === 0 ? v : v.toFixed(1));

  return (
    <div className="summary-card overflow-hidden relative">
      {/* 우상단 라벨 */}
      <div className="absolute top-2 right-2 text-xs space-y-1">
        <div className="flex items-center gap-1">
          <span className="text-red-500">★</span>
          <span>예측 PER</span>
        </div>
        <div className="flex items-center gap-1">
          <span className="text-blue-500">●</span>
          <span>현재 PER</span>
        </div>
      </div>

      <div className="px-2 pb-1 pt-2">
        <ResponsiveContainer width="100%" height={height}>
          <LineChart data={data} margin={{ top: 12, right: 12, left: 6, bottom: 6 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="x"
              type="number"
              domain={[xmin, xmax]}
              tickFormatter={tickFormatter}
              tick={{ fontSize: 12 }}
              axisLine={false}
            />
            <YAxis dataKey="y" type="number" domain={[0, 1]} hide />

            <Line dataKey="y" dot={false} stroke="#2563eb" strokeWidth={2} isAnimationActive={false} />

            <ReferenceLine x={mean} stroke="#6b7280" strokeDasharray="4 4" />
            <ReferenceLine x={current} stroke="#3b82f6" strokeDasharray="4 4" />
            <ReferenceLine x={expected} stroke="#ef4444" strokeDasharray="4 4" />

            {/* 현재=파란 원, 예측=빨간 별 */}
            <Scatter data={[{ x: current, y: points[0].y }]} fill="#3b82f6" shape="circle" />
            <Scatter data={[{ x: expected, y: points[1].y }]} fill="#ef4444" shape="star" />

          </LineChart>
        </ResponsiveContainer>

        <div className="flex justify-between text-xs text-gray-500 mt-0 px-0">
          <span>{tickFormatter(xmin)}</span>
          <span className="font-medium">평균 PER</span>
          <span>{tickFormatter(xmax)}</span>
        </div>
      </div>
    </div>
  );
}
