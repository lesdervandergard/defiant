import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export const TrendChart = ({ data }) => (
  <ResponsiveContainer width="100%" height={240}>
    <LineChart data={data} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
      <XAxis dataKey="month" fontSize={12} />
      <YAxis allowDecimals={false} fontSize={12} />
      <Tooltip />
      <Line type="monotone" dataKey="count" name="Records" stroke="#0f766e" strokeWidth={2.5} dot />
    </LineChart>
  </ResponsiveContainer>
);

export const CountBarChart = ({ data, xKey = "name", color = "#0f766e", name = "Count" }) => (
  <ResponsiveContainer width="100%" height={240}>
    <BarChart data={data} margin={{ top: 8, right: 16, left: -16, bottom: 0 }}>
      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
      <XAxis dataKey={xKey} fontSize={12} interval={0} />
      <YAxis allowDecimals={false} fontSize={12} />
      <Tooltip />
      <Bar dataKey="count" name={name} fill={color} radius={[4, 4, 0, 0]} />
    </BarChart>
  </ResponsiveContainer>
);
