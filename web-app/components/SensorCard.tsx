interface SensorCardProps {
  title: string;
  value: string;
  subtitle: string;
}

export default function SensorCard({
  title,
  value,
  subtitle,
}: SensorCardProps) {
  return (
    <div className="sensor-card">
      <p className="sensor-title">{title}</p>
      <h2 className="sensor-value">{value}</h2>
      <p className="sensor-subtitle">{subtitle}</p>
    </div>
  );
}
