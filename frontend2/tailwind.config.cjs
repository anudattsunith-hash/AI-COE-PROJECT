/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: '#0a0f24',
        'navy-light': '#0d1529'
      }
    },
  },
  plugins: [require('daisyui')],
  daisyui: {
    themes: ['dark']
  }
}
