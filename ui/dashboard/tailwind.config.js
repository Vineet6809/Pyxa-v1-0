/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'celestial': {
          primary: '#2c435d',
          glass: 'rgba(44, 67, 93, 0.5)',
          border: '#4a6480'
        }
      }
    },
  },
  plugins: [],
}
