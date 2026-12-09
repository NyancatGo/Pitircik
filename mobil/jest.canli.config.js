module.exports = {
  testEnvironment: 'node',
  testMatch: ['**/__tests__/canli-api-test.ts'],
  transform: {
    '^.+\\.[tj]sx?$': ['babel-jest', { presets: ['babel-preset-expo'] }],
  },
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/$1',
  },
};
