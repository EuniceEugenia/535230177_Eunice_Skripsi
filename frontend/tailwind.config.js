/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#7A3691',
        secondary: '#CD2179',
        bg: '#F8F9FA',
        card: '#FFFFFF',
        safe: '#10B981',
        risk: '#CD2179'
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
