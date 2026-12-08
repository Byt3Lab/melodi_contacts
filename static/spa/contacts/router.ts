// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'contacts-root', component: EmptyView },
    { path: '/all', name: 'contacts-all', component: EmptyView },
    { path: '/persons', name: 'contacts-persons', component: EmptyView },
    { path: '/companies', name: 'contacts-companies', component: EmptyView },
    { path: '*', name: 'contacts-fallback', component: EmptyView },
  ],
});
