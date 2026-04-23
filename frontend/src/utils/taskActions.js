import { ElMessage } from 'element-plus'

import { deleteTask } from '../api/tasks'

export async function performTaskDeletion(taskId, options = {}) {
  const {
    successMessage = '任务已删除',
    onSuccess
  } = options

  await deleteTask(taskId)
  ElMessage.success(successMessage)

  if (onSuccess) {
    await onSuccess()
  }
}
