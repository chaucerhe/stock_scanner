# PRD: IM 即时通讯工具 v1.0

## 1. Project DNA
实现以手机号为身份标识的点对点富文本即时通信。

## 2. First Action Path
用户输入手机号 → 验证码登录 → 选择联系人 → 发送消息 → 对方实时接收。

## 3. Technical Constraints

### 3.1 Data Model

```
User {
    id: string (UUID),
    phone: string (unique, 11-digit),
    nickname: string,
    avatar_url: string | null,
    created_at: timestamp,
}

Message {
    id: string (UUID),
    sender_id: string (FK -> User.id),
    receiver_id: string (FK -> User.id),
    type: enum { TEXT, IMAGE },
    content: string (text body or image URL),
    image_metadata: { width: int, height: int, size_bytes: int } | null,
    status: enum { SENT, DELIVERED, READ },
    created_at: timestamp,
}

Conversation {
    id: string (UUID),
    participant_a: string (FK -> User.id),
    participant_b: string (FK -> User.id),
    last_message_id: string (FK -> Message.id),
    updated_at: timestamp,
}
```

### 3.2 State Machine

```
Message.status:
    SENT ──► DELIVERED ──► READ

Auth.session:
    PENDING_SMS ──► ACTIVE ──► EXPIRED
```

### 3.3 Technical Decisions

| 维度 | 选型 | 理由 |
|------|------|------|
| 通信协议 | WebSocket | 全双工，天然适合 IM 实时推送 |
| 图片存储 | 服务端本地存储 + 压缩 | V1 不引入 OSS/CDN，限制单图 ≤ 5MB |
| 图片压缩 | 服务端缩略图生成（最大宽高 1080px） | 控制带宽和存储成本 |
| 登录方式 | 短信验证码（模拟/第三方 SMS） | 手机号 + 验证码，无密码体系 |
| 消息可靠性 | 客户端 ACK + 服务端持久化 | 确保消息不丢失 |

## 4. Feature Spec

### 4.1 手机号登录

- 用户输入 11 位手机号，服务端校验格式。
- 服务端生成 6 位数字验证码，通过日志/模拟通道返回（V1 不接入真实 SMS 网关）。
- 用户输入验证码，匹配通过后签发 session token。
- Token 有效期 7 天，过期需重新验证。

### 4.2 联系人管理

- 用户可通过手机号搜索并添加联系人。
- 联系人列表按最近消息时间降序排列。
- 支持显示联系人昵称和头像。

### 4.3 文字消息

- 发送方输入文字，点击发送。
- 服务端通过 WebSocket 实时推送到接收方。
- 消息状态流转：SENT → DELIVERED → READ。
- 支持离线消息：接收方不在线时消息持久化，上线后拉取。

### 4.4 图片消息

- 发送方选择本地图片（限制 ≤ 5MB，格式 jpg/png/webp）。
- 客户端本地压缩后上传至服务端。
- 服务端生成缩略图（最大宽高 1080px），存储原图和缩略图。
- 接收方先加载缩略图，点击可查看原图。
- 图片消息与文字消息共享同一消息流。

### 4.5 会话列表

- 展示所有一对一会话。
- 每个会话显示：对方昵称、头像、最后一条消息摘要、最后消息时间。
- 未读消息数角标。

## 5. Not-To-Do List

- ❌ 严禁开发视频消息功能（含短视频、大视频、视频通话）。
- ❌ 严禁开发红包/支付/钱包任何金融相关功能。
- ❌ 严禁开发朋友圈/动态/Feed 流任何社交内容分发功能。
- ❌ 严禁在 V1 阶段引入任何转场动画、粒子特效、骨架屏等视觉增强。
- ❌ 严禁开发群聊功能（V1 仅一对一聊天）。
- ❌ 严禁接入真实第三方 SMS 网关（V1 使用日志输出验证码）。
- ❌ 严禁引入 CDN/OSS 等外部存储服务（V1 服务端本地存储）。