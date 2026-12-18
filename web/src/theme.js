// Aplica un tema JSON (mismo esquema que usa Kotlin/Compose) como variables CSS.
export function applyTheme(theme, fontScale = 1) {
  if (!theme) return;
  const p = theme.palette, ty = theme.typography || {}, c = theme.cells || {}, s = theme.syntax || {};
  const v = {
    '--bg': p.background, '--surface': p.surface, '--primary': p.primary, '--on-primary': p.onPrimary || '#fff',
    '--on-surface': p.onSurface, '--muted': p.muted, '--border': p.border || p.muted, '--error': p.error,
    '--ui-font': ty.uiFont || 'system-ui', '--code-font': ty.codeFont || 'monospace',
    '--base-size': `${(ty.baseSizeSp || 15) * fontScale}px`, '--code-size': `${(ty.codeSizeSp || 13) * fontScale}px`,
    '--line-height': ty.lineHeight || 1.5,
    '--md-bg': c.markdown?.background || 'transparent', '--radius': `${c.markdown?.borderRadiusDp ?? 8}px`,
    '--code-bg': c.code?.background || p.surface, '--code-border': c.code?.borderColor || p.border,
    '--accent-python': c.code?.accentByEngine?.python || '#F2C14E', '--accent-r': c.code?.accentByEngine?.r || '#4FA3E0',
    '--out-bg': c.output?.background || p.background, '--out-max': `${c.output?.maxHeightDp || 480}px`,
    '--syn-keyword': s.keyword, '--syn-string': s.string, '--syn-number': s.number, '--syn-comment': s.comment, '--syn-function': s.function,
    '--active-line': theme.mode === 'dark' ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.04)',
  };
  const root = document.documentElement;
  for (const [k, val] of Object.entries(v)) if (val != null) root.style.setProperty(k, String(val));
  root.dataset.mode = theme.mode;
  document.querySelector('meta[name=theme-color]')?.setAttribute('content', p.surface);
}
