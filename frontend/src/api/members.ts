import client from './client';
import type { APIResponse, Member, MemberCreate, MemberUpdate } from '../types';

/** 获取成员列表 */
export async function listMembers(): Promise<APIResponse<Member[]>> {
  const res = await client.get('/members');
  return res.data;
}

/** 创建成员 */
export async function createMember(data: MemberCreate): Promise<APIResponse<Member>> {
  const res = await client.post('/members', data);
  return res.data;
}

/** 更新成员 */
export async function updateMember(
  memberId: number,
  data: MemberUpdate
): Promise<APIResponse<Member>> {
  const res = await client.put(`/members/${memberId}`, data);
  return res.data;
}

/** 删除成员 */
export async function deleteMember(memberId: number): Promise<APIResponse<null>> {
  const res = await client.delete(`/members/${memberId}`);
  return res.data;
}
