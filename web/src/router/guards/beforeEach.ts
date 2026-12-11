import type { Router, RouteLocationNormalized, NavigationGuardNext } from 'vue-router'  // 引入 vue-router
import { ref, nextTick } from 'vue'  // 引入 vue
import NProgress from 'nprogress'  // 引入 nprogress
import { useSettingStore } from '@/store/modules/setting'  // 引入 setting
import { useUserStore } from '@/store/modules/user'  // 引入 user
import { useMenuStore } from '@/store/modules/menu'  // 引入 menu
import { setWorktab } from '@/utils/navigation'  // 引入 navigation
import { setPageTitle } from '../utils/utils'  // 引入 utils
import { fetchGetMenuList } from '@/api/system-manage'  // 引入 system-manage
import { registerDynamicRoutes } from '../utils/registerRoutes'  // 引入 registerRoutes
import { AppRouteRecord } from '@/types/router'  // 引入 router
import { RoutesAlias } from '../routesAlias'  // 引入 routesAlias
import { menuDataToRouter } from '../utils/menuToRouter'  // 引入 menuToRouter
import { asyncRoutes } from '../routes/asyncRoutes'  // 引入 asyncRoutes
import { loadingService } from '@/utils/ui'  // 引入 ui
import { useCommon } from '@/composables/useCommon'  // 引入 useCommon
import { useWorktabStore } from '@/store/modules/worktab'  // 引入 worktab
import { fetchGetUserInfo, fetchGetUserRoutes } from '@/api/auth'  // 引入 auth
import { StorageKeyManager } from '@/utils/storage/storage-key-manager'  // 引入 storage-key-manager
import { $t } from '@/locales'  // 引入 locales
// 空行
// 是否已注册动态路由 ｜ 原注释
const isRouteRegistered = ref(false)  // 路由注册标记
// 空行
// 跟踪是否需要关闭 loading ｜ 原注释
const pendingLoading = ref(false)  // loading 标记
const storageKeyManager = new StorageKeyManager()  // 创建存储管理器
// 空行
const hydrateUserStateFromStorage = (userStore: ReturnType<typeof useUserStore>) => {  // 定义 hydrateUserStateFromStorage
  try {  // try 开始
    const storageKey = storageKeyManager.getStorageKey('userStore')  // 定义 storageKey
    const persisted = localStorage.getItem(storageKey)  // 定义 persisted
    if (!persisted) {  // 条件判断
      return  // 返回值
    }  // 块结束
// 空行
    const parsed = JSON.parse(persisted)  // 定义 parsed
    if (parsed?.accessToken && !userStore.accessToken) {  // 条件判断
      userStore.setToken(parsed.accessToken, parsed.refreshToken)  // 代码行
    }  // 块结束
    if (parsed?.info && (!userStore.info || Object.keys(userStore.info).length === 0)) {  // 条件判断
      userStore.setUserInfo(parsed.info)  // 代码行
    }  // 块结束
    if (Array.isArray(parsed?.availableTenants) && userStore.availableTenants.length === 0) {  // 条件判断
      userStore.setAvailableTenants(parsed.availableTenants)  // 代码行
    }  // 块结束
    if (typeof parsed?.needSelectTenant === 'boolean') {  // 条件判断
      userStore.setNeedSelectTenant(parsed.needSelectTenant)  // 代码行
    }  // 块结束
    if (parsed?.isLogin && !userStore.isLogin) {  // 条件判断
      userStore.setLoginStatus(true)  // 代码行
    }  // 块结束
  } catch (error) {  // 代码行
    console.warn('[RouterGuard] hydrate user state failed:', error)  // 代码行
  }  // 块结束
}  // 块结束
// 空行
/**  // 注释开始
 * 设置路由全局前置守卫  // 注释内容
 */  // 注释结束
export function setupBeforeEachGuard(router: Router): void {  // 安装前置守卫
  router.beforeEach(  // 注册前置回调
    async (  // 代码行
      to: RouteLocationNormalized,  // 参数 to
      from: RouteLocationNormalized,  // 参数 from
      next: NavigationGuardNext  // 代码行
    ) => {  // 代码行
      try {  // try 开始
        await handleRouteGuard(to, from, next, router)  // 执行守卫主流程
      } catch (error) {  // 代码行
        console.error('路由守卫处理失败:', error)  // 代码行
        next('/exception/500')  // 跳 500 页
      }  // 块结束
    }  // 块结束
  )  // 代码行
// 空行
  // 设置后置守卫以关闭 loading 和进度条 ｜ 原注释
  setupAfterEachGuard(router)  // 调用 setupAfterEachGuard
}  // 块结束
// 空行
/**  // 注释开始
 * 设置路由全局后置守卫  // 注释内容
 */  // 注释结束
function setupAfterEachGuard(router: Router): void {  // 函数 setupAfterEachGuard
  router.afterEach(() => {  // 代码行
    // 关闭进度条 ｜ 原注释
    const settingStore = useSettingStore()  // 定义 settingStore
    if (settingStore.showNprogress) {  // 条件判断
      NProgress.done()  // 结束进度条
    }  // 块结束
// 空行
    // 关闭 loading 效果 ｜ 原注释
    if (pendingLoading.value) {  // 条件判断
      nextTick(() => {  // 调用 nextTick
        loadingService.hideLoading()  // 隐藏 loading
        pendingLoading.value = false  // 清除标记
      })  // 回调结束
    }  // 块结束
  })  // 回调结束
}  // 块结束
// 空行
/**  // 注释开始
 * 处理路由守卫逻辑  // 注释内容
 */  // 注释结束
async function handleRouteGuard(  // 异步函数 handleRouteGuard
  to: RouteLocationNormalized,  // 参数 to
  from: RouteLocationNormalized,  // 参数 from
  next: NavigationGuardNext,  // 参数 next
  router: Router  // 代码行
): Promise<void> {  // 签名结束
  const settingStore = useSettingStore()  // 定义 settingStore
  const userStore = useUserStore()  // 定义 userStore
// 空行
  // 处理进度条 ｜ 原注释
  if (settingStore.showNprogress) {  // 条件判断
    NProgress.start()  // 开始进度条
  }  // 块结束
// 空行
  // 处理登录状态 ｜ 原注释
  if (!(await handleLoginStatus(to, userStore, next))) {  // 校验登录状态
    return  // 返回值
  }  // 块结束
// 空行
  // 处理动态路由注册 ｜ 原注释
  if (!isRouteRegistered.value && userStore.isLogin) {  // 检查路由注册
    await handleDynamicRoutes(to, from, next, router)  // 注册动态路由
    return  // 返回值
  }  // 块结束
// 空行
  // 处理根路径跳转到首页 ｜ 原注释
  if (userStore.isLogin && isRouteRegistered.value && handleRootPathRedirect(to, next)) {  // 处理根路径
    return  // 返回值
  }  // 块结束
// 空行
  // 处理已知的匹配路由 ｜ 原注释
  if (to.matched.length > 0) {  // 路由已匹配
    setWorktab(to)  // 更新工作标签
    setPageTitle(to)  // 设置页标题
    next()  // 调用 next
    return  // 返回值
  }  // 块结束
// 空行
  // 尝试刷新路由重新注册 ｜ 原注释
  if (userStore.isLogin && !isRouteRegistered.value) {  // 条件判断
    await handleDynamicRoutes(to, from, next, router)  // 注册动态路由
    return  // 返回值
  }  // 块结束
// 空行
  // 未匹配到路由，跳转到 404 ｜ 原注释
  next(RoutesAlias.Exception404)  // 跳 404 页
}  // 块结束
// 空行
/**  // 注释开始
 * 处理登录状态  // 注释内容
 */  // 注释结束
async function handleLoginStatus(  // 异步函数 handleLoginStatus
  to: RouteLocationNormalized,  // 参数 to
  userStore: ReturnType<typeof useUserStore>,  // 参数 userStore
  next: NavigationGuardNext  // 代码行
): Promise<boolean> {  // 签名结束
  hydrateUserStateFromStorage(userStore)  // 恢复本地状态
  if (!userStore.isLogin && to.path !== RoutesAlias.Login && !to.meta.noLogin) {  // 未登录拦截
    userStore.logOut()  // 清空登录状态
    next(RoutesAlias.Login)  // 跳登录页
    return false  // 返回值
  }  // 块结束
  if (userStore.needSelectTenant && to.path !== RoutesAlias.SelectTenant) {  // 需选择租户
    next(RoutesAlias.SelectTenant)  // 跳租户页
    return false  // 返回值
  }  // 块结束
  return true  // 返回值
}  // 块结束
// 空行
/**  // 注释开始
 * 处理动态路由注册  // 注释内容
 */  // 注释结束
async function handleDynamicRoutes(  // 异步函数 handleDynamicRoutes
  to: RouteLocationNormalized,  // 参数 to
  from: RouteLocationNormalized,  // 参数 from
  next: NavigationGuardNext,  // 参数 next
  router: Router  // 代码行
): Promise<void> {  // 签名结束
  try {  // try 开始
    // 显示 loading 并标记 pending ｜ 原注释
    pendingLoading.value = true  // 标记 loading
    loadingService.showLoading()  // 显示 loading
// 空行
    // 获取用户信息 ｜ 原注释
    const userStore = useUserStore()  // 定义 userStore
    const isRefresh = from.path === '/'  // 判断是否刷新
    if (isRefresh || !userStore.info || Object.keys(userStore.info).length === 0) {  // 条件判断
      try {  // try 开始
        const response = await fetchGetUserInfo()  // 拉取用户信息
// 空行
        // 检查响应是否成功 ｜ 原注释
        if (!response.success || !response.data) {  // 条件判断
          throw new Error(response.msg || $t('login.errors.userInfoFailed'))  // 代码行
        }  // 块结束
// 空行
        userStore.setUserInfo(response.data as any)  // 保存用户信息
      } catch (error) {  // 代码行
        console.error('获取用户信息失败', error)  // 代码行
        userStore.logOut()  // 清空登录状态
      }  // 块结束
    }  // 块结束
// 空行
    await getMenuData(router)  // 获取并注册菜单
// 空行
    // 处理根路径跳转 ｜ 原注释
    if (handleRootPathRedirect(to, next)) {  // 条件判断
      return  // 返回值
    }  // 块结束
// 空行
    next({  // 调用 next
      path: to.path,  // 参数 path
      query: to.query,  // 参数 query
      hash: to.hash,  // 参数 hash
      replace: true  // 代码行
    })  // 回调结束
  } catch (error) {  // 代码行
    console.error('动态路由注册失败:', error)  // 代码行
    next('/exception/500')  // 跳 500 页
  }  // 块结束
}  // 块结束
// 空行
/**  // 注释开始
 * 获取菜单数据  // 注释内容
 */  // 注释结束
async function getMenuData(router: Router): Promise<void> {  // 异步函数 getMenuData
  try {  // try 开始
    if (useCommon().isFrontendMode.value) {  // 条件判断
      await processFrontendMenu(router)  // 等待异步
    } else {  // else 分支
      await processBackendMenu(router)  // 等待异步
    }  // 块结束
  } catch (error) {  // 代码行
    handleMenuError(error)  // 调用 handleMenuError
    throw error  // 代码行
  }  // 块结束
}  // 块结束
// 空行
/**  // 注释开始
 * 处理前端控制模式的菜单逻辑  // 注释内容
 */  // 注释结束
async function processFrontendMenu(router: Router): Promise<void> {  // 异步函数 processFrontendMenu
  const menuList = asyncRoutes.map((route) => menuDataToRouter(route))  // 转换本地菜单
// 空行
  await registerAndStoreMenu(router, menuList)  // 注册菜单路由
}  // 块结束
// 空行
/**  // 注释开始
 * 处理后端控制模式的菜单逻辑  // 注释内容
 */  // 注释结束
async function processBackendMenu(router: Router): Promise<void> {  // 异步函数 processBackendMenu
  try {  // try 开始
    // 使用专门的用户路由接口 ｜ 原注释
    const response = await fetchGetUserRoutes()  // 拉取用户路由
// 空行
    if (!response.success || !response.data) {  // 条件判断
      throw new Error(response.msg || $t('router.errors.userRoutesFailed'))  // 代码行
    }  // 块结束
// 空行
    // 转换后端路由数据为前端路由格式 ｜ 原注释
    const routes = (response.data as any)?.routes || response.data || []  // 兼容返回格式
    const menuList = convertBackendRoutesToFrontend(routes)  // 转换后端路由
    await registerAndStoreMenu(router, menuList)  // 注册菜单路由
  } catch (error) {  // 代码行
    console.error('获取后端路由失败:', error)  // 代码行
    // 降级到模拟菜单数据 ｜ 原注释
    const { menuList } = await fetchGetMenuList()  // 降级拉菜单
    await registerAndStoreMenu(router, menuList)  // 注册菜单路由
  }  // 块结束
}  // 块结束
// 空行
/**  // 注释开始
 * 转换后端路由数据为前端路由格式  // 注释内容
 */  // 注释结束
function convertBackendRoutesToFrontend(routes: any[]): AppRouteRecord[] {  // 函数 convertBackendRoutesToFrontend
  const convertRoute = (route: any): AppRouteRecord => {  // 定义 convertRoute
    const converted: AppRouteRecord = {  // 代码行
      name: route.name,  // 参数 name
      path: route.path,  // 参数 path
      component: route.component,  // 参数 component
      meta: {  // 代码行
        title: route.title,  // 参数 title
        icon: route.icon || undefined,  // 参数 icon
        order: route.order,  // 参数 order
        isHide: route.isHide,  // 参数 isHide
        isHideTab: route.isHideTab,  // 参数 isHideTab
        keepAlive: route.keepAlive,  // 参数 keepAlive
        fixedTab: route.fixedTab,  // 参数 fixedTab
        isFullPage: route.isFullPage,  // 参数 isFullPage
        isIframe: route.isIframe,  // 参数 isIframe
        link: route.link,  // 参数 link
        activePath: route.activePath,  // 参数 activePath
        // 处理权限列表，确保格式正确 ｜ 原注释
        authList:  // 代码行
          route.meta?.authList?.map((auth: any) => ({  // 代码行
            authMark: auth.authMark,  // 参数 authMark
            title: auth.authTitle || auth.title || auth.authMark  // 代码行
          })) || [],  // 代码行
        ...route.meta  // 代码行
      }  // 块结束
    }  // 块结束
// 空行
    // 处理子路由 ｜ 原注释
    if (route.children && route.children.length > 0) {  // 条件判断
      converted.children = route.children.map((child: any) => convertRoute(child))  // 代码行
    }  // 块结束
// 空行
    return converted  // 返回值
  }  // 块结束
// 空行
  return Array.isArray(routes) ? routes.map((route) => convertRoute(route)) : []  // 返回值
}  // 块结束
// 空行
/**
 * 前端统一隐藏的菜单
 * 通过 name 或 path 匹配，命中后标记为隐藏，不在菜单中展示
 */
const HIDDEN_MENU_RULES = [
  { name: 'GitHub', path: '/outside/iframe/GitHub' },
  { name: 'Tenant', path: '/system/tenant' }
]

/**
 * 递归标记需要隐藏的菜单
 */
function applyHiddenMenuRules(menuList: AppRouteRecord[]): AppRouteRecord[] {
  return menuList.map((item) => {
    const shouldHide = HIDDEN_MENU_RULES.some(
      (rule) => item.name === rule.name || item.path === rule.path
    )
    return {
      ...item,
      meta: shouldHide ? { ...item.meta, isHide: true } : item.meta,
      children: item.children ? applyHiddenMenuRules(item.children) : item.children
    }
  })
}
// 空行
/**  // 注释开始
 * 递归过滤空菜单项  // 注释内容
 */  // 注释结束
function filterEmptyMenus(menuList: AppRouteRecord[]): AppRouteRecord[] {  // 函数 filterEmptyMenus
  return menuList  // 返回值
    .map((item) => {  // 代码行
      // 如果有子菜单，先递归过滤子菜单 ｜ 原注释
      if (item.children && item.children.length > 0) {  // 条件判断
        const filteredChildren = filterEmptyMenus(item.children)  // 定义 filteredChildren
        return {  // 返回值
          ...item,  // 代码行
          children: filteredChildren  // 代码行
        }  // 块结束
      }  // 块结束
      return item  // 返回值
    })  // 回调结束
    .filter((item) => {  // 代码行
      // 过滤掉布局组件且没有子菜单的项 ｜ 原注释
      const isEmptyLayoutMenu =  // 定义 isEmptyLayoutMenu
        item.component === RoutesAlias.Layout && (!item.children || item.children.length === 0)  // 代码行
// 空行
      // 过滤掉组件为空字符串且没有子菜单的项，但保留有外链的菜单项 ｜ 原注释
      const isEmptyComponentMenu =  // 定义 isEmptyComponentMenu
        item.component === '' &&  // 代码行
        (!item.children || item.children.length === 0) &&  // 代码行
        item.meta.isIframe !== true &&  // 代码行
        !item.meta.link  // 代码行
// 空行
      return !(isEmptyLayoutMenu || isEmptyComponentMenu)  // 返回值
    })  // 回调结束
    .sort((a, b) => {  // 代码行
      const orderA = a.meta?.order ?? 9999  // 定义 orderA
      const orderB = b.meta?.order ?? 9999  // 定义 orderB
      return orderA - orderB  // 返回值
    })  // 回调结束
}  // 块结束
// 空行
/**  // 注释开始
 * 注册路由并存储菜单数据  // 注释内容
 */  // 注释结束
async function registerAndStoreMenu(router: Router, menuList: AppRouteRecord[]): Promise<void> {  // 异步函数 registerAndStoreMenu
  if (!isValidMenuList(menuList)) {  // 条件判断
    throw new Error($t('router.errors.menuListFailed'))  // 代码行
  }  // 块结束
  const menuStore = useMenuStore()  // 定义 menuStore
  // 递归过滤掉为空的菜单项，并标记需隐藏的菜单 ｜ 原注释
  const list = filterEmptyMenus(applyHiddenMenuRules(menuList))  // 定义 list
  menuStore.setMenuList(list)  // 保存菜单列表
  registerDynamicRoutes(router, list)  // 注册动态路由
  isRouteRegistered.value = true  // 标记已注册
  useWorktabStore().validateWorktabs(router)  // 校验工作标签
}  // 块结束
// 空行
/**  // 注释开始
 * 处理菜单相关错误  // 注释内容
 */  // 注释结束
function handleMenuError(error: unknown): void {  // 函数 handleMenuError
  console.error('菜单处理失败:', error)  // 代码行
  useUserStore().logOut()  // 调用 useUserStore
  throw error instanceof Error ? error : new Error($t('router.errors.menuListFailed'))  // 代码行
}  // 块结束
// 空行
/**  // 注释开始
 * 验证菜单列表是否有效  // 注释内容
 */  // 注释结束
function isValidMenuList(menuList: AppRouteRecord[]): boolean {  // 函数 isValidMenuList
  return Array.isArray(menuList) && menuList.length > 0  // 返回值
}  // 块结束
// 空行
/**  // 注释开始
 * 重置路由相关状态  // 注释内容
 */  // 注释结束
export function resetRouterState(): void {  // 函数 resetRouterState
  isRouteRegistered.value = false  // 代码行
  const menuStore = useMenuStore()  // 定义 menuStore
  menuStore.removeAllDynamicRoutes()  // 移除动态路由
  menuStore.setMenuList([])  // 清空菜单
}  // 块结束
// 空行
/**  // 注释开始
 * 处理根路径跳转到首页  // 注释内容
 */  // 注释结束
function handleRootPathRedirect(to: RouteLocationNormalized, next: NavigationGuardNext): boolean {  // 函数 handleRootPathRedirect
  if (to.path === '/') {  // 条件判断
    const { homePath } = useCommon()  // 获取首页路径
    if (homePath.value) {  // 条件判断
      next({ path: homePath.value, replace: true })  // 跳首页
      return true  // 返回值
    }  // 块结束
  }  // 块结束
  return false  // 返回值
}  // 块结束
