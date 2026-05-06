<template>
  <el-container class="app-shell">
    <el-aside width="240px">
      <h1>EduAgent</h1>
      <el-menu router>
        <el-menu-item index="/student">Student Workspace</el-menu-item>
        <el-menu-item index="/teacher">Teacher Console</el-menu-item>
        <el-menu-item index="/admin">Admin Console</el-menu-item>
      </el-menu>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
}
</style>
