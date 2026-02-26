module.exports = {
  content: [
    './index.html',
    './src/**/*.{js,jsx,ts,tsx}'
  ],
  theme: {
    extend: {},
  },
  plugins: [require('daisyui')],
  daisyui: {
    themes: [
      {
        nexus: {
          'primary': '#9b5cff',
          'secondary': '#0071ce',
          'accent': '#9b5cff',
          'neutral': '#0b1221',
          'base-100': '#071024',
          'info': '#3abff8',
          'success': '#36d399',
          'warning': '#fbbd23',
          'error': '#f87272',
        }
      }
    ]
  }
}
