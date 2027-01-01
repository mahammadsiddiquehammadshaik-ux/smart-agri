import React from 'react';
import Svg, { Circle, Line, Path } from 'react-native-svg';

interface Props {
  size?: number;
}

/**
 * SMART AGRI Emblem: Leaf silhouette integrated with circuit traces and central AI core node.
 */
export const SmartAgriLogo: React.FC<Props> = ({ size = 48 }) => (
  <Svg width={size} height={size} viewBox="0 0 64 64" fill="none">
    {/* Outer AI ring */}
    <Circle cx="32" cy="32" r="29" stroke="#10B981" strokeWidth="2" strokeOpacity="0.45" />
    {/* Leaf outline */}
    <Path
      d="M48 16C31 16 18 25 18 42C18 44.5 18.6 46.8 19.6 48.8C22 49.4 24.6 49.8 27.4 49.8C42.5 49.8 50 37 50 20.5C50 18.8 49.2 17.2 48 16Z"
      fill="rgba(16, 185, 129, 0.18)"
      stroke="#34D399"
      strokeWidth="2.2"
      strokeLinejoin="round"
    />
    {/* Stem / Central circuit spine */}
    <Path d="M16 50L34 32" stroke="#34D399" strokeWidth="2.2" strokeLinecap="round" />
    {/* Circuit branches */}
    <Line x1="27" y1="39" x2="27" y2="29" stroke="#10B981" strokeWidth="1.8" strokeLinecap="round" />
    <Line x1="34" y1="32" x2="43" y2="32" stroke="#10B981" strokeWidth="1.8" strokeLinecap="round" />
    {/* AI intelligence nodes */}
    <Circle cx="34" cy="32" r="4" fill="#34D399" />
    <Circle cx="27" cy="28" r="2.5" fill="#10B981" />
    <Circle cx="44" cy="32" r="2.5" fill="#10B981" />
  </Svg>
);
