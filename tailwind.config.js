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
          bg: '#111111',
          surface: '#1a1a1a',
          text: '#EDEDED',
          muted: '#888888',
          border: '#2C2C2C',
        },
        status: {
          new: '#ef4444',    // red-500
          seen: '#f59e0b',   // amber-500
          known: '#22c55e',  // green-500
        },
      },
      fontFamily: {
        jp: ['Noto Sans JP', 'Hiragino Kaku Gothic ProN', 'Yu Gothic', 'Meiryo', 'sans-serif'],
      },
    },
  },
  plugins: [],
}