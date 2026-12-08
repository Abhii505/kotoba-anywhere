/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        deck: {
          bg: '#0B0B0A',
          surface: '#141412',
          raised: '#1B1A17',
          text: '#F2EBDD',
          muted: '#928B7E',
          border: '#2B2822',
          accent: '#E65A3F',
          moss: '#89A57A',
          brass: '#D4A64C',
        },
        status: {
          new: '#E65A3F',
          seen: '#D4A64C',
          known: '#89A57A',
        },
      },
      fontFamily: {
        jp: ['Noto Sans JP', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', 'Meiryo', 'sans-serif'],
        display: ['Yu Mincho', 'Hiragino Mincho ProN', 'Noto Serif JP', 'Times New Roman', 'serif'],
        label: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}