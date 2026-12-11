import { RoutesAlias } from '@/router/routesAlias'
import { AppRouteRecord } from '@/types/router'

export const routes: AppRouteRecord[] = [
  {
    name: 'Workspace',
    path: '/workspace',
    component: RoutesAlias.Layout,
    meta: {
      title: 'menus.workspace.title',
      icon: '&#xe742;',
      order: 2
    },
    children: [
      {
        path: 'product_dp',
        name: 'ProductDp',
        component: '/workspace/product_dp/index',
        meta: {
          title: 'menus.workspace.product_dp',
          icon: '&#xe775;',
          auth: ['product-dp:btn:list']
        }
      },
      {
        path: 'hr_dp',
        name: 'HrDp',
        component: '/workspace/hr_dp/index',
        meta: {
          title: 'menus.workspace.hr_dp',
          icon: '&#xe608;',
          auth: ['hr-dp:btn:list']
        }
      }
    ]
  }
]

export default routes
