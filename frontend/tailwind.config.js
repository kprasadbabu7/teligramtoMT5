export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe',
          500: '#3b82f6', 600: '#2563eb', 700: '#1d4ed8', 900: '#1e3a5f',
        },
        dark: {
          900: '#0d1117', 800: '#161b22', 700: '#21262d',
          600: '#30363d', 500: '#484f58',
        },
      },
    },
  },
  plugins: [],
}
