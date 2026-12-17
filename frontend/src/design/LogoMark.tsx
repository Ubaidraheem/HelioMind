import { logoSvg } from './logo';

export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <span
      className="logo-mark"
      style={{ width: size, height: size }}
      aria-hidden="true"
      dangerouslySetInnerHTML={{ __html: logoSvg() }}
    />
  );
}
