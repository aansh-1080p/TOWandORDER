/** Diagrammatic street-grid illustration. It is intentionally not a geographic map. */
export default function HeroAtlas({ labels }: { labels: string[] }) {
  const labelPositions = [[45, 245], [222, 265], [338, 194], [282, 99]];
  return <svg className="hero-atlas" viewBox="0 0 490 360" role="img" aria-label="Illustrated street grid with marked parking pressure points; diagram not to scale">
    <defs>
      <pattern id="atlas-grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#516958" strokeWidth=".5" opacity=".42"/></pattern>
      <pattern id="atlas-dots" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".55" fill="#b7c5ae" opacity=".25"/></pattern>
    </defs>
    <rect width="490" height="360" fill="url(#atlas-grid)"/>
    <rect x="20" y="20" width="450" height="320" fill="url(#atlas-dots)" stroke="#78917c" strokeWidth=".8"/>
    <g fill="none" stroke="#9db09a" strokeWidth="2" opacity=".68">
      <path d="M25 260 C92 214 113 202 172 226 S276 280 468 205"/>
      <path d="M35 96 C110 130 126 142 220 128 S332 70 465 92"/>
      <path d="M92 26 C116 100 116 162 94 335"/>
      <path d="M260 24 C237 91 267 155 285 197 S309 289 286 338"/>
      <path d="M402 23 C369 103 375 213 433 336"/>
    </g>
    <g fill="none" stroke="#d66d4b" strokeWidth="4" strokeLinecap="round">
      <path d="M96 265 C161 216 203 230 260 239 S346 239 399 213"/>
      <path d="M180 127 C222 130 244 110 273 108"/>
    </g>
    <g fill="#d66d4b" stroke="#efe9d9" strokeWidth="2">
      <circle cx="118" cy="250" r="7"/><circle cx="260" cy="239" r="8"/><circle cx="399" cy="213" r="7"/><circle cx="272" cy="109" r="6"/>
    </g>
    <g fill="#f3ecda" fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace" fontSize="9" letterSpacing="1.2">
      {labels.slice(0, 4).map((label, index) => <text key={`${label}-${index}`} x={labelPositions[index][0]} y={labelPositions[index][1]}>{String(index + 1).padStart(2, "0")} / {label.slice(0, 18).toUpperCase()}</text>)}
    </g>
    <g fill="#c5d1ba" fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace" fontSize="9" letterSpacing="1.4">
      <text x="34" y="47">12.97° N</text><text x="363" y="323">77.59° E</text>
    </g>
    <rect x="30" y="297" width="182" height="30" fill="#173b32" stroke="#708e75" strokeWidth=".8"/>
    <circle cx="45" cy="312" r="3.5" fill="#d66d4b"/>
    <text x="56" y="315" fill="#e4e9d9" fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace" fontSize="9" letterSpacing="1">PRESSURE POINT / SCHEMATIC</text>
  </svg>;
}
