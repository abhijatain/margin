// Tailwind v4 runs as a single PostCSS plugin; no tailwind.config file is needed.
// Design tokens live in lib/design/tokens.css.
const config = {
  plugins: { "@tailwindcss/postcss": {} },
};

export default config;
