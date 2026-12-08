// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_contacts';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) return res.data;
  return res;
}

function extractError(err: any, fallback: string): string {
  return err?.data?.error?.message || err?.response?.error?.message || err?.message || fallback;
}

export const store = new MelodiStore({
  state: {
    activeTab: 'all', // all | persons | companies
    stats: { total: 0, persons: 0, companies: 0, customers: 0 },
    items: [] as any[],
    search: '',
    sourceModuleFilter: '',
    loading: false,
    saving: false,
    error: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['all', 'persons', 'companies'].includes(tab) ? tab : 'all';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        total: Number(stats?.total || 0),
        persons: Number(stats?.persons || 0),
        companies: Number(stats?.companies || 0),
        customers: Number(stats?.customers || 0),
      };
    },
    SET_ITEMS(state, items: any[]) {
      state.items = Array.isArray(items) ? items : [];
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
    },
    SET_SOURCE_FILTER(state, val: string) {
      state.sourceModuleFilter = val || '';
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
  },

  actions: {
    async fetchAll({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const params = new URLSearchParams({ limit: '200' });
        if (state.activeTab === 'persons') params.set('contact_type', 'person');
        if (state.activeTab === 'companies') params.set('contact_type', 'company');
        if (state.search.trim()) params.set('search', state.search.trim());
        if (state.sourceModuleFilter.trim()) params.set('source_module', state.sourceModuleFilter.trim());

        const [statsRes, listRes] = await Promise.all([
          api.get(`${API_BASE}/stats`, { notifyOnError: false }),
          api.get(`${API_BASE}/contacts?${params.toString()}`, { notifyOnError: false }),
        ]);
        commit('SET_STATS', unwrapData(statsRes, {}));
        commit('SET_ITEMS', unwrapData(listRes, []));
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement des contacts.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async saveContact({ commit, dispatch }: any, { id, payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        if (id) {
          await api.put(`${API_BASE}/contacts/${encodeURIComponent(id)}`, payload, { notifyOnSuccess: successMessage });
        } else {
          await api.post(`${API_BASE}/contacts`, payload, { notifyOnSuccess: successMessage });
        }
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteContact({ commit, dispatch }: any, { id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/contacts/${encodeURIComponent(id)}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },
  },
});
