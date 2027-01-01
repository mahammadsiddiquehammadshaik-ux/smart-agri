import React from 'react';
import { Text, View } from 'react-native';
import Svg, { Polyline, Circle } from 'react-native-svg';
import { Colors } from '../theme/colors';

interface Props {
  values: number[];
  color?: string;
  height?: number;
  unit?: string;
}

export const MiniLineChart: React.FC<Props> = ({
  values,
  color = Colors.emeraldBright,
  height = 72,
  unit = '%',
}) => {
  if (!values || values.length === 0) {
    return <Text style={{ color: Colors.textMuted, fontSize: 12 }}>No telemetry history yet.</Text>;
  }

  const width = 280;
  const minVal = Math.min(...values, 0);
  const maxVal = Math.max(...values, 100);
  const range = maxVal - minVal || 1;

  const points = values.map((v, idx) => {
    const x = values.length === 1 ? width / 2 : (idx / (values.length - 1)) * (width - 16) + 8;
    const y = height - 10 - ((v - minVal) / range) * (height - 20);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const last = values[values.length - 1];
  const lastCoords = points[points.length - 1].split(',');

  return (
    <View>
      <Svg width="100%" height={height} viewBox={`0 0 ${width} ${height}`}>
        <Polyline
          fill="none"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={points.join(' ')}
        />
        <Circle cx={lastCoords[0]} cy={lastCoords[1]} r="4" fill={color} />
      </Svg>
      <Text style={{ color: Colors.textSecondary, fontSize: 11, marginTop: 2 }}>
        Latest: {last}
        {unit} ({values.length} samples)
      </Text>
    </View>
  );
};
