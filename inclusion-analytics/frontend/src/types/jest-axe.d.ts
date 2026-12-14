declare module "jest-axe" {
  export const toHaveNoViolations: any;
  export function axe(html: any, options?: any): Promise<any>;
}

declare namespace jest {
  interface Matchers<R, T = {}> {
    toHaveNoViolations(): R;
  }
}
