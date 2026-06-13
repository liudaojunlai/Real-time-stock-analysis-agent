<template>
  <div class="p-4">
    <h3 class="text-sm font-medium mb-3 text-gray-300">预警列表</h3>
    <div v-if="alerts.length === 0" class="text-sm text-gray-500">暂无告警</div>
    <div v-for="alert in alerts" :key="alert.id" class="flex items-center justify-between py-2 border-b border-gray-700">
      <div>
        <span class="text-sm">{{ alert.name }}</span>
        <span class="text-xs text-gray-400 ml-2">{{ alert.alert_type }}</span>
        <span v-if="alert.threshold" class="text-xs text-yellow-400 ml-1">{{ alert.threshold }}</span>
      </div>
      <button @click="$emit('remove', alert.id)" class="text-xs text-red-400 hover:text-red-300">删除</button>
    </div>

    <!-- Notifications -->
    <div v-if="notifications.length > 0" class="mt-4">
      <h4 class="text-sm font-medium mb-2 text-yellow-400">触发通知</h4>
      <div v-for="n in notifications" :key="n.triggered_at" class="text-xs text-gray-300 py-1">
        {{ n.message }}
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  alerts: { type: Array, default: () => [] },
  notifications: { type: Array, default: () => [] },
})

defineEmits(['remove'])
</script>
